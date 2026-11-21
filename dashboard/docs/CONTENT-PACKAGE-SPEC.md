# Conuco content package spec, conuco-content/1

## SUMMARY
Version 1, 2026-11-17 (dashboard 1.34.0). Checker: `dashboard/content_pkg.py`.
A content package is one folder per lab or course.
Conuco core reads a package only through its manifest. A customer can add, change or remove packages without touching the core.

## FOLDER LAYOUT
```
<package-id>/
  manifest.json        required; the only file core reads first
  lessons/ docs/ ...   course content the manifest lists
  openedx/             optional: an Open edX importable course export (OLX folder or .tar.gz)
  labs/<lab-id>/       optional: topology files, setup and grading scripts the manifest names
```

## MANIFEST.JSON

| Field | Required | Meaning |
| --- | --- | --- |
| `spec` | yes | `conuco-content/1` |
| `name` | yes | Display name |
| `id` | yes | Lower case letters, digits and hyphens; unique across the instance |
| `version` | yes | X.Y.Z of this package |
| `type` | yes | `course`, `lab` or `course+lab` |
| `owner` | yes | Who owns the content (the customer for anything in the content zone) |
| `min_core_version` | yes | Lowest Conuco core version that can load it |
| `content.openedx` | course | Path to Open edX importable content inside the package, or null until one exists |
| `content.files` | no | Course files the package carries, paths inside the package |
| `labs[]` | lab | One entry per lab, below |
| `qualification.maps_to` | yes | The qualification this package counts toward; feeds the command view counts |
| `qualification.validity_days` | yes, may be null | How long the qualification lasts; null means requal and delinquent cannot be counted yet |

### LABS[]

| Field | Meaning |
| --- | --- |
| `id` | Lab id, unique in the package |
| `images[]` | Container images, pinned by tag or digest before release |
| `resources.cpu`, `resources.memory`, `resources.time_limit_minutes` | Per student limits (memory like `512 MB` or `2 GB`; time 1 to 1440 minutes) |
| `network.layout` | The topology in words or a file inside the package; `network.links` optional |
| `grading[]` | End-state checks: `id`, `check` (what is checked), optional `script` inside the package |
| `reset` | How the lab returns to its starting state |

## RULES
1. Core reads packages only through `manifest.json`. Paths a manifest names must stay inside the package folder. The checker refuses anything else.
2. A format change bumps the spec version (`conuco-content/2`). Core keeps reading the old version for at least one release.
3. Packages live in the customer's content zone, outside the locked core folder. Nothing in a package flows back to the owner.
4. The checker never runs anything a package names. Grading and reset scripts run only inside the lab container.
5. No credentials in a package. Lab passwords are set by the platform at launch.

## COMMANDS
```
python3 dashboard/content_pkg.py check <package folder>
python3 dashboard/content_pkg.py scan <content zone> --core 1.0.0
python3 dashboard/content_pkg.py --self-test
```
