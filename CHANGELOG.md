# Changelog

## v0.20.0 (2026-12-17)

### Bug fixes

- Register kconfig outputs also on skipped runs (ycore-010) ([`1c79ebd`](https://github.com/yanga-project/yanga-core/commit/1c79ebd11a3c5b01d9ca5683dbabeaea1f70059e))

### Features

- Keep header sources apart from compiled sources (ycore-009) ([`f7b3357`](https://github.com/yanga-project/yanga-core/commit/f7b3357ecde8edc937b33df2a7aa8611a2e4e82e))
- Title the generated feature page variant feature selection (ycore-008) ([`d393189`](https://github.com/yanga-project/yanga-core/commit/d3931895eb049815cbc746fbfe0e57e2e9a6f8e7))

### Documentation

- Document the report level tags integration and container (ycore-007) ([`329b53a`](https://github.com/yanga-project/yanga-core/commit/329b53a0e9f56bcfc5c5f3d18d6529167ce1643c))

## v0.19.0 (2026-11-29)

### Features

- Variant aggregated report kind (ycore-006) ([`bf8207f`](https://github.com/yanga-project/yanga-core/commit/bf8207f6e8148ad7714c32443ef72eab997609c8))

## v0.18.0 (2026-11-22)

### Features

- Tagged report entries (ycore-005) ([`92224a6`](https://github.com/yanga-project/yanga-core/commit/92224a68830215e26c80fc1d38732d8c8c01905b))
- Component path, containers and repository url for the reports (ycore-004) ([`7965d86`](https://github.com/yanga-project/yanga-core/commit/7965d866983861f5c1871c390bd92a8a0f88eb29))

## v0.17.0 (2026-11-20)

### Features

- Keep own_sources and external on the resolved component (ycore-001) ([`7b1fd19`](https://github.com/yanga-project/yanga-core/commit/7b1fd19160aeb96be04054f06f8997176625c508))

## v0.16.0 (2026-11-20)

### Features

- Resolved component keeps what it integrates (ycore-003) ([`94b1b82`](https://github.com/yanga-project/yanga-core/commit/94b1b82c9dcb2849deb7c1388aaeda3edffda1a7))

## v0.15.0 (2026-11-19)

### Features

- Testing blocks per framework on components and variants (ycore-002) ([`c06b1c0`](https://github.com/yanga-project/yanga-core/commit/c06b1c0f5b41086208fb1318371320656635ae9c))

### Documentation

- Set up the backlog with ycore-001 and ycore-002 ([`4b3be15`](https://github.com/yanga-project/yanga-core/commit/4b3be15f929fb2d2cf1a955e0fee484333bbd843))

## v0.14.2 (2026-11-09)

### Bug fixes

- Build the files listed in all_files of a report entry ([`9d360d2`](https://github.com/yanga-project/yanga-core/commit/9d360d2c2e6b2837d0a2159ed07fcc467989df08))

## v0.14.1 (2026-11-09)

### Bug fixes

- List lint results after the sources in the report toc ([`17e86f5`](https://github.com/yanga-project/yanga-core/commit/17e86f5c9d016ddaa239592f2b1f68561cbcb8fe))

## v0.14.0 (2026-11-08)

### Features

- Write publish manifests and render the spl overview from them ([`100f5d3`](https://github.com/yanga-project/yanga-core/commit/100f5d35346f30f89841b5516d1692e042e6a79f))

## v0.13.3 (2026-11-04)

### Bug fixes

- Always regenerate the report config and list test results after sources ([`c7d8319`](https://github.com/yanga-project/yanga-core/commit/c7d83193d98bf915abb106bef35d760ab022f547))

## v0.13.2 (2026-11-04)

### Bug fixes

- Update pip and certifi for the emsign ca incident and require python 3.11 ([`f0a1bba`](https://github.com/yanga-project/yanga-core/commit/f0a1bbacaf94813929ae4b3296600b3db9d4fca6))

## v0.13.1 (2026-10-20)

### Bug fixes

- List every selected component in the report config ([`cdd423e`](https://github.com/yanga-project/yanga-core/commit/cdd423e89b7d791a2a5b4e068a29292327f5974e))

## v0.13.0 (2026-10-19)

### Features

- Add container and integration components ([`7dd4977`](https://github.com/yanga-project/yanga-core/commit/7dd497708116a2212c403b8288429aaac2577e56))

## v0.12.0 (2026-09-18)

### Features

- Edit selections per feature model with features cli ([`0d5af9c`](https://github.com/yanga-project/yanga-core/commit/0d5af9c564ce5edc14e8e9fd4ebe95a0468784b9))

## v0.11.0 (2026-09-16)

### Features

- Dual feature model, split product and platform ([`ba8801c`](https://github.com/yanga-project/yanga-core/commit/ba8801caf29defb3fa28dbd5410d3fd1e53b5958))
- Add option to rename kconfig generated artifacts ([`e28629c`](https://github.com/yanga-project/yanga-core/commit/e28629ce39cf2344da59c7bebd2a236d7b3040a0))

## v0.10.0 (2026-09-03)

### Features

- Detect multiple pipeline declarations ([`effc927`](https://github.com/yanga-project/yanga-core/commit/effc9279dd62d1685951e162d0667c84ee4d594b))
- Add platform specific pipeline support ([`a1301ee`](https://github.com/yanga-project/yanga-core/commit/a1301eeae35367eaacacaeefa1ea4615ef7e3aa6))
- Add support for pipelime file include and step selection ([`49b2475`](https://github.com/yanga-project/yanga-core/commit/49b2475dda4b0663bf01fbea2df7d76760232f17))

## v0.9.0 (2026-07-04)

### Features

- Add support for spl reports ([`7aa00d9`](https://github.com/yanga-project/yanga-core/commit/7aa00d944a7e47c7b28ba47bc6fda05f6b014571))
- Open external report links in a new tab ([`2ca8427`](https://github.com/yanga-project/yanga-core/commit/2ca8427593bffdbf1638794872b0c117888d6883))
- Support component, variant and spl report scopes ([`d994e3e`](https://github.com/yanga-project/yanga-core/commit/d994e3ec0890b1b4f985ad5f1aefaab9f924b8b7))

## v0.8.0 (2026-06-22)

### Features

- Clarify component domain naming ([`eba7f1e`](https://github.com/yanga-project/yanga-core/commit/eba7f1eefa85e8648452746b6035950bbc46dcd8))

## v0.7.0 (2026-06-22)

### Features

- Redesign component data lifecycle ([`09249d3`](https://github.com/yanga-project/yanga-core/commit/09249d3f72b5af07550c9ab2b2955dde79199b7e))

## v0.6.0 (2026-06-13)

### Features

- Adopt py-app-dev config provenance and multi-source install api ([`ec2f15e`](https://github.com/yanga-project/yanga-core/commit/ec2f15eebb7c9385cd5b9a8dd9bc5d53e9889216))

## v0.5.0 (2026-06-10)

### Features

- Track configuration provenance for dependency management ([`f52181e`](https://github.com/yanga-project/yanga-core/commit/f52181e3625dac80720fc1b7ef79e0cc8bf875d8))

## v0.4.0 (2026-05-08)

### Features

- Add argument for pristine runs ([`a84b1f8`](https://github.com/yanga-project/yanga-core/commit/a84b1f8babca1ce30b43cfa0e0ec55a68dfee220))

## v0.3.0 (2026-05-01)

### Features

- Add effective component resolution to infoproject ([`46f3cf7`](https://github.com/yanga-project/yanga-core/commit/46f3cf7210d312359d45d016e31de56f4d59525e))
- Distinguish between variant and component specific build targets ([`08db671`](https://github.com/yanga-project/yanga-core/commit/08db67187ee5478b87f1b41b98b0ff73acefbf63))

## v0.2.0 (2026-04-26)

### Features

- Add command to print the project info ([`c12b73d`](https://github.com/yanga-project/yanga-core/commit/c12b73d71047e1e82ca7d24cca7c5450ea833c48))

## v0.1.2 (2026-03-11)

### Bug fixes

- Generate report step output path is incorrect ([`b0dca3e`](https://github.com/yanga-project/yanga-core/commit/b0dca3e5b7d04e2ef5bb9a23973e62a607a8d33b))

## v0.1.1 (2026-03-11)

### Bug fixes

- Create artifacts locator uses different paths as spl-paths ([`05e570e`](https://github.com/yanga-project/yanga-core/commit/05e570e6b3071fd70a9bb1cbe4b2d9a9b9dc2f08))

## v0.1.0 (2026-03-10)

### Features

- Add type hints support with py.typed file ([`1f2bde9`](https://github.com/yanga-project/yanga-core/commit/1f2bde907311c63d507a5530a3ffa94551a4c169))

## v0.0.1 (2026-03-10)

### Bug fixes

- Update class method to use self for better type hinting ([`5891a28`](https://github.com/yanga-project/yanga-core/commit/5891a2857b16ae58b6994ee6a21ed682c0a36a5e))

### Documentation

- Refactor to avoid duplicates in agents, readme and docs ([`722d47f`](https://github.com/yanga-project/yanga-core/commit/722d47f95cd4a015fb4914e0e751505fe015fbfc))

## v0.0.0 (2026-03-09)
