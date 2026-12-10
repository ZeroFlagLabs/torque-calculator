# Torque Calculator

ZeroFlagLabs | Windows desktop application | v2.0.2

Analytical tightening torque and required thread engagement estimates for threaded fasteners. Version 2.0.0 modernises the original v1.0 application and independently reviews and corrects its engineering calculation basis.

## v2.0.2 dialogue colour maintenance

Application-owned dialogues now use the approved pale blue-grey background, white content panels and matching blue tab palette. Existing geometry, controls, calculation methods and reference data are unchanged.

## v2.0.1 dialogue consistency maintenance

Standardised dialogue formatting and content, modern scrollbars, consistent update checkboxes and About/Updates information. Inspector dropdowns use native Windows 11 appearance, release focus on selection or dismissal and retain the reading position when precision changes. Calculation methods and data are unchanged.

## Download

Download the [latest Windows portable ZIP](https://github.com/ZeroFlagLabs/torque-calculator/releases/latest), extract the single unsigned EXE and run it. Verify the SHA-256 in the release notes. No installer or separate Python runtime required.

## Calculation methods

- **API 6A Flange:** Annex H assembly torque, using a 50% yield target and tensile stress area.
- **Valve Bonnet:** pressure-separation preload and maximum preload based on 83% of tensile yield strength and the design minimum thread-root area; Annex H torque equation adopted.
- **Control Line Block:** ASME PCC-1-2022 Appendix K torque equation, corresponding preload bounds and a yield-based estimate of thread engagement adapted from Machinery's Handbook.

All torque methods use basic pitch diameter. The Annex H thread-friction denominator uses the subtraction sign in Equation (H.3). The design minimum root diameter follows ASME B1.1-2024, Section 8.3.1(f)(1). An infeasible preload range is identified explicitly.

Smart thread selection, diameter-dependent material yield lookup with manual entry, editable cap screw bearing dimensions, live results, Inspect Results and PNG/clipboard reports. Reset restores the active mode only. Settings provides assumptions, references, optional stable-release checks and application information. Updates are not downloaded or installed automatically.

## Scope and validation

These are analytical estimates, not a complete flange or closure-bolting design assessment. The methods assume a single friction coefficient, equal fastener load sharing and, where applicable, the thread root as the governing minimum section. The calculation does not establish gasket seating, load combinations, special flange limits, material suitability or ultimate tensile rupture versus stripping. Actual bearing geometry and certified material properties govern.

Independent engineering checks covered all 735 catalogue records and the three methods, and reproduced all 74 applicable rounded entries of API 6A Table H.2. The simplified relative engagement strength factor was checked against the earlier expression across both governing branches. Refer to Settings for references and limitations.

## Development and licences

See [development](docs/DEVELOPMENT.md), [reference data](docs/REFERENCE_DATA.md), [third-party notices](docs/THIRD_PARTY_NOTICES.md) and [LGPL rebuild instructions](docs/ONEFILE_REBUILD_AND_LGPL.md). Original application code and artwork are MIT licensed. Reference datasets and third-party components retain their respective rights and licences.
