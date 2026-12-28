# Vendored third-party packages (CustomTkinter UI)

These packages are vendored so the Ubuntu .deb installs and runs
offline — CustomTkinter is not in the Ubuntu 24.04 apt archive.

| Package | Version | License | Source |
| --- | --- | --- | --- |
| customtkinter | 6.0.0 | MIT (Copyright (c) 2023 Tom Schimansky) | https://pypi.org/project/customtkinter/ |
| darkdetect | 0.8.0 | BSD-3-Clause | https://pypi.org/project/darkdetect/ |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | https://pypi.org/project/packaging/ |

License texts are in `licenses/`. `darkdetect` is required by
CustomTkinter (system light/dark detection); `packaging` is
required by CustomTkinter's theme/version handling. The .deb
installs these under `/usr/share/ai-translator/vendor/` and
`main.py` adds that directory to `sys.path` — they are not
installed system-wide and do not conflict with any apt package.
