"""Build one report per variant that aggregates the trace items of all its builds."""

import json
import shutil
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from mashumaro import DataClassDictMixin
from py_app_dev.core.exceptions import UserNotificationException
from py_app_dev.core.logging import logger
from pypeline.domain.execution_context import ExecutionContext
from pypeline.domain.pipeline import PipelineStep

from yanga_core.domain.execution_context import UserVariantRequest
from yanga_core.domain.generated_file import GeneratedFile
from yanga_core.domain.publish_manifest import PUBLISH_MANIFEST_FILE_NAME, ManifestEntry, PublishKind, PublishManifest
from yanga_core.domain.reports import REPORT_CONFIG_FILE_NAME, ReportData, ReportRelevantFiles, ReportRelevantFileType, ReportScope, VariantReportData
from yanga_core.domain.spl_paths import SPLPaths
from yanga_core.steps.register_spl_paths import get_registered_spl_paths
from yanga_core.steps.sphinx_build_report import run_sphinx
from yanga_core.steps.write_publish_manifest import get_commit, get_repository_url, to_site_link


@dataclass
class BuildVariantAggregatedReportsConfig(DataClassDictMixin):
    #: Sphinx source directory (holds conf.py), relative to the project root.
    source_dir: str = "."
    #: Front page of the report, as Sphinx's root_doc; the published page is <root_doc>.html.
    root_doc: str = "index"


def get_build_name(manifest: PublishManifest) -> str:
    """The parts that are set of `<platform>/<build type>`, as `SPLPaths` names the build folder; `default` when none is."""
    return "/".join(part for part in (manifest.platform, manifest.build_type) if part) or "default"


def find_needs_files(builds: list[PublishManifest], build_dir: Path) -> dict[str, Path]:
    """The `needs.json` of each build, by build name: the file beside the page of the build's first REPORT entry. A build without that file is left out."""
    files: dict[str, Path] = {}
    for build in builds:
        report = next((entry for entry in build.entries if entry.kind == PublishKind.REPORT), None)
        if report and (file := (build_dir / report.link).parent / "needs.json").is_file():
            files[get_build_name(build)] = file
    return files


class BuildVariantAggregatedReports(PipelineStep[ExecutionContext]):
    """Merge the `needs.json` of the builds of each variant and render the variant aggregated report with Sphinx."""

    def __init__(self, execution_context: ExecutionContext, group_name: str | None = None, config: dict[str, Any] | None = None) -> None:
        super().__init__(execution_context, group_name, config)
        self.logger = logger.bind()
        self.user_config = BuildVariantAggregatedReportsConfig.from_dict(config) if config else BuildVariantAggregatedReportsConfig()

    def get_name(self) -> str:
        return self.__class__.__name__

    def get_needs_dependency_management(self) -> bool:
        return False

    def run(self) -> int:
        spl_paths = get_registered_spl_paths(self.execution_context)
        builds_by_variant: dict[str, list[PublishManifest]] = defaultdict(list)
        for manifest in self.execution_context.data_registry.find_data(PublishManifest):
            if manifest.scope != ReportScope.VARIANT or not manifest.variant:
                continue
            build_name = get_build_name(manifest)
            # The first part of the name is the folder of the build beside the aggregated folder.
            if build_name.split("/")[0] == SPLPaths.AGGREGATED_DIR_NAME:
                raise UserNotificationException(f"Build {manifest.variant}/{build_name}: the name '{SPLPaths.AGGREGATED_DIR_NAME}' is taken by the variant aggregated report.")
            if any(get_build_name(build) == build_name for build in builds_by_variant[manifest.variant]):
                raise UserNotificationException(f"Variant {manifest.variant} has two builds with the name '{build_name}'.")
            builds_by_variant[manifest.variant].append(manifest)
        for variant in sorted(builds_by_variant):
            self.build_variant_report(spl_paths, variant, builds_by_variant[variant])
        return 0

    def build_variant_report(self, spl_paths: SPLPaths, variant: str, builds: list[PublishManifest]) -> None:
        report_dir = spl_paths.get_variant_aggregated_report_dir(variant)
        # Empty first, so no page of an earlier run is published.
        if report_dir.exists():
            shutil.rmtree(report_dir)
        variant_data = self.write_merged_trace_items(variant, builds, spl_paths)
        report_config = ReportData(project_dir=self.project_root_dir, scope=ReportScope.VARIANT_AGGREGATED, variant_name=variant, variant_data=variant_data)
        report_config_file = report_dir / REPORT_CONFIG_FILE_NAME
        GeneratedFile(report_config_file, report_config.to_json_string()).to_file()
        root_doc = self.user_config.root_doc
        run_sphinx(self.execution_context, report_config_file, self.project_root_dir / self.user_config.source_dir, report_dir, root_doc)
        manifest = PublishManifest(
            scope=ReportScope.VARIANT_AGGREGATED,
            build_time=datetime.now(UTC).isoformat(timespec="seconds"),
            variant=variant,
            commit=get_commit(self.project_root_dir),
            repository_url=get_repository_url(self.project_root_dir),
            entries=[ManifestEntry(PublishKind.REPORT, "Variant aggregated report", to_site_link(report_dir / f"{root_doc}.html", spl_paths.build_dir))],
        )
        GeneratedFile(spl_paths.get_variant_aggregated_dir(variant) / PUBLISH_MANIFEST_FILE_NAME, manifest.to_json_string()).to_file()
        self.execution_context.data_registry.insert(manifest, self.get_name())
        self.logger.info(f"Rendered aggregated report of variant {variant} to {report_dir}")

    def write_merged_trace_items(self, variant: str, builds: list[PublishManifest], spl_paths: SPLPaths) -> VariantReportData | None:
        if not (needs_files := find_needs_files(builds, spl_paths.build_dir)):
            self.logger.info(f"No build of variant {variant} wrote a needs.json; the aggregated report has no trace items.")
            return None
        try:
            from sphinx_needs_trace import merge_needs_files
        except ImportError:
            self.logger.info("The extra yanga-core[trace] is not installed; the aggregated report has no trace items.")
            return None
        try:
            merged = merge_needs_files(needs_files)
        except ValueError as error:
            # The message of the package names the file that cannot be read.
            raise UserNotificationException(str(error)) from error
        merged_file = spl_paths.get_variant_aggregated_dir(variant) / "needs.json"
        GeneratedFile(merged_file, json.dumps(merged, indent=2)).to_file()
        return VariantReportData(
            files=[ReportRelevantFiles(target=UserVariantRequest(variant), file_type=ReportRelevantFileType.OTHER, files_to_be_included=[merged_file], tags=["trace-items"])]
        )

    def get_inputs(self) -> list[Path]:
        return []

    def get_outputs(self) -> list[Path]:
        # Not statically known: the output root comes from the registered SPLPaths at run time.
        return []

    def update_execution_context(self) -> None:
        pass
