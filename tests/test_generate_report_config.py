import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from py_app_dev.core.data_registry import DataRegistry

from tests.utils import assert_element_of_type
from yanga_core.docs.sphinx import SphinxReportConfig
from yanga_core.domain.components import Component
from yanga_core.domain.execution_context import ExecutionContext, UserRequest, UserRequestScope, UserRequestTarget
from yanga_core.domain.reports import ComponentReportData, ReportData, ReportRelevantFiles, ReportRelevantFileType, ReportScope
from yanga_core.steps.generate_report_config import GenerateReportConfig


@pytest.fixture
def env(tmp_path: Path) -> ExecutionContext:
    env = Mock(spec=ExecutionContext)
    env.project_root_dir = tmp_path
    env.variant_name = "mock_variant"
    env.spl_paths = Mock()
    env.spl_paths.variant_build_dir = tmp_path / "build"
    env.spl_paths.get_component_build_dir = lambda name: tmp_path / "build" / name
    env.data_registry = DataRegistry()
    env.platform = None
    env.user_request = UserRequest(UserRequestScope.VARIANT, variant_name="mock_variant")
    env.components = []
    return env


@pytest.fixture
def env_with_platform(tmp_path: Path) -> ExecutionContext:
    env = Mock(spec=ExecutionContext)
    env.project_root_dir = tmp_path
    env.variant_name = "mock_variant"
    env.spl_paths = Mock()
    env.spl_paths.variant_build_dir = tmp_path / "build"
    env.spl_paths.get_component_build_dir = lambda name: tmp_path / "build" / name
    env.data_registry = DataRegistry()
    env.platform = Mock()
    env.platform.name = "test_platform"
    env.user_request = UserRequest(UserRequestScope.VARIANT, variant_name="mock_variant", build_type="Debug")
    env.components = []
    return env


def test_check_paths(env: ExecutionContext) -> None:
    """Test generating report config when no ReportRelevantFiles are registered."""
    step = GenerateReportConfig(env)
    assert step.output_dir == env.spl_paths.variant_build_dir


def test_generate_report_config_empty_registry(env: ExecutionContext) -> None:
    """Test generating report config when no ReportRelevantFiles are registered."""
    step = GenerateReportConfig(env)
    step.run()

    report_config_file = env.spl_paths.variant_build_dir / "report_config.json"
    assert report_config_file.exists()

    config_data = json.loads(report_config_file.read_text())
    assert config_data["variant_name"] == "mock_variant"
    assert config_data["platform_name"] == ""
    assert config_data["components"] == []


def test_generate_report_config_lists_selected_component_without_files(env: ExecutionContext) -> None:
    container = Component(name="container", path=env.project_root_dir / "src" / "container")
    env.components = [container]  # type: ignore[misc]

    GenerateReportConfig(env).run()

    config_data = SphinxReportConfig.from_dict(json.loads((env.spl_paths.variant_build_dir / "report_config.json").read_text()))
    assert [component.name for component in config_data.components] == ["container"]
    assert config_data.components[0].files == []


def test_generate_report_config_records_component_path_and_subcomponents(env: ExecutionContext) -> None:
    root = env.project_root_dir
    led = Component(name="led", path=root / "src" / "light" / "led", is_subcomponent=True)
    button = Component(name="button", path=root / ".yanga" / "ext" / "drivers" / "button", external="drivers", is_subcomponent=True)
    light = Component(name="light", path=root / "src" / "light", subcomponents=[led, button])
    app = Component(name="app", path=root / "src" / "app")
    light_test = Component(name="light_test", path=root / "test" / "light", integrates=["led", "button"])
    env.configure_mock(components=[light, led, button, app, light_test])

    GenerateReportConfig(env).run()

    config_data = SphinxReportConfig.from_dict(json.loads((env.spl_paths.variant_build_dir / "report_config.json").read_text()))
    assert {component.name: (component.path, component.subcomponents, component.integrates) for component in config_data.components} == {
        "light": ("src/light", ["led", "button"], []),
        "led": ("src/light/led", [], []),
        "button": (".yanga/ext/drivers/button", [], []),
        "app": ("src/app", [], []),
        "light_test": ("test/light", [], ["led", "button"]),
    }


def test_generate_report_config_with_components(env_with_platform: ExecutionContext) -> None:
    """Test generating report config with ReportRelevantFiles for multiple components."""
    component1_docs_target = UserRequest(
        UserRequestScope.COMPONENT,
        target=UserRequestTarget.DOCS,
        component_name="component1",
    )
    component1_report_target = UserRequest(
        UserRequestScope.COMPONENT,
        target=UserRequestTarget.REPORT,
        component_name="component1",
    )
    component2_test_target = UserRequest(
        UserRequestScope.COMPONENT,
        target=UserRequestTarget.TEST,
        component_name="component2",
    )

    env_with_platform.data_registry.insert(
        ReportRelevantFiles(
            target=component1_docs_target,
            file_type=ReportRelevantFileType.DOCS,
            files_to_be_included=[Path("component1/docs/file1.md"), Path("component1/docs/file2.md")],
        ),
        "test_provider",
    )
    env_with_platform.data_registry.insert(
        ReportRelevantFiles(
            target=component1_report_target,
            file_type=ReportRelevantFileType.SOURCES,
            files_to_be_included=[Path("component1/src/main.cpp"), Path("component1/src/utils.cpp")],
        ),
        "test_provider",
    )
    env_with_platform.data_registry.insert(
        ReportRelevantFiles(
            target=component2_test_target,
            file_type=ReportRelevantFileType.TEST_RESULT,
            files_to_be_included=[Path("component2/test_results.xml")],
        ),
        "test_provider",
    )
    variant_target = UserRequest(
        UserRequestScope.VARIANT,
        target=UserRequestTarget.REPORT,
    )
    env_with_platform.data_registry.insert(
        ReportRelevantFiles(
            target=variant_target,
            file_type=ReportRelevantFileType.OTHER,
            files_to_be_included=[Path("variant_file.txt")],
        ),
        "test_provider",
    )

    step = GenerateReportConfig(env_with_platform)
    step.run()

    report_config_file = env_with_platform.spl_paths.variant_build_dir / "report_config.json"
    config_data = SphinxReportConfig.from_dict(json.loads(report_config_file.read_text()))

    assert config_data.variant_name == "mock_variant"
    assert config_data.platform_name == "test_platform"
    assert config_data.build_type == "Debug"
    assert len(config_data.components) == 2

    component1_config = assert_element_of_type(config_data.components, ComponentReportData, lambda c: c.name == "component1")
    assert set(component1_config.docs_files) == {Path("component1/docs/file1.md"), Path("component1/docs/file2.md")}
    assert set(component1_config.sources) == {Path("component1/src/main.cpp"), Path("component1/src/utils.cpp")}

    component2_config = assert_element_of_type(config_data.components, ComponentReportData, lambda c: c.name == "component2")
    assert set(component2_config.test_results) == {Path("component2/test_results.xml")}

    for config in [component1_config, component2_config]:
        for field in ["lint_results", "coverage_results", "other_files"]:
            assert config.__getattribute__(field) == []


def test_always_runs(env: ExecutionContext) -> None:
    assert GenerateReportConfig(env).needs_dependency_management is False


def test_report_data_variant_aggregated_scope(tmp_path: Path) -> None:
    data = ReportData(project_dir=tmp_path, scope=ReportScope.VARIANT_AGGREGATED, variant_name="V1")

    restored = ReportData.from_dict(json.loads(data.to_json_string()))

    assert restored.scope == ReportScope.VARIANT_AGGREGATED
    assert restored.has_variant_aggregated_scope
    assert not (restored.has_component_scope or restored.has_variant_scope or restored.has_spl_scope)
    assert restored.title == "V1"
