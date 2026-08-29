# Vendored agent_link provenance

## Source

- Local audited source: `external/Agent_link/components/agent_link/`
- Vendored destination: `firmware/task005_agent_link_rorolee_min/components/agent_link/`
- Component-declared version: `0.1.0`
- Component-declared license: MIT
- Preserved license: `LICENSE.agent_link`
- Source `LICENSE` SHA-256: `c70802054f21efb67fcc376b495fb66c1c5aadac49abbc0e0393d4400a4116e2`

The source directory is ignored/untracked in the root repository. The files below
were audited and copied byte-for-byte. No vendored SDK file may be patched in
TASK-005.

## Manifest algorithm

1. Recursively enumerate files.
2. Normalize each relative path to `/` separators.
3. Sort by normalized relative path using ordinal ordering.
4. Compute lowercase SHA-256 for each file.
5. Form one `relative/path<TAB>sha256` line per file.
6. Join lines with LF and UTF-8 encode the result.
7. SHA-256 the complete manifest text.

Expected and copied component manifest:

```text
file_count = 17
manifest_sha256 = 8bb11e14ea505397988dd8e73564078d9e5ae347d47e36872cbdbb4f4946e575
```

## Per-file manifest

```text
CMakeLists.txt	e5e5215d37857e5276124593a554f2c09b48fc112b2f3974ccbf63411210b0d2
idf_component.yml	779214c7facf130ff8771cf4f21891cb94f77323bf11d0a40374f6dc7713315d
include/agent_link.h	93a6853e52fa63d7828bf058343f24de73f2c9591d4f87ad154e1988ca420ccf
include/agent_link_caps.h	4fe325715238f56a24d02f80acdd9699a44b63c1133e05f98e3c14344c55535e
include/agent_link_io.h	4c97e178705bc55d7798d0c80160e728a4ebf338d72a193417bd2d4d96a7c657
include/agent_link_transport.h	30fc6dc8fe817aca58887356768a3256ca91985eb8620dc28d4b458f8461e2c1
portal/connecting.html	dd2ee91c633ea0df9d5a435c15523ffdabff2ae76d1408e86a72fd7497e69237
portal/portal.html	4074a071dddcb49a9e0a5922021ee44f0e434c85a2811f0cd0f61aeb23cc83e2
portal/README.md	83f8c67903ba415c2493fa03d3fd875675e5bb707d9ab872600cf399c94dca8f
README.md	e1b69f1866cef9255a18190fd42e7e2d2a8dedb43adc5cd818a3bfc591f2eb30
src/agent_link.cpp	c3ef3bde8d27ac313866ae33618abcbcff8893a0b181d6ec9c51861497a3e50b
src/protocol.cpp	2e03ad13b4efe19f72bafb88d5258cb5c0fc3147efbe2cc262c35e50696b0de2
src/protocol.h	81e2a1fe1445f2ea69611553494e58cc754a7d9267fd07e6957a516195c97072
src/transport_ble.cpp	59e52167a28d1f11309f6ae233729afd5a11e14dc9e8833b19313adbc5664060
src/transport_wifi.cpp	b9197dbf8b8054f744051a32e979c927f08ba067eb7c471285824763792189e0
src/wifi_provision.cpp	66b688ba9803e514bb0fa2f8f93c5bf75005dea664539f93a678bf4ee7d27115
src/wifi_provision.h	29f67bc2535ce9309bbfee2f4b00add85c151e6afa72405001ec70f4dea7b354
```

Source and destination manifests were compared immediately after copying and
matched exactly before project code was added.
