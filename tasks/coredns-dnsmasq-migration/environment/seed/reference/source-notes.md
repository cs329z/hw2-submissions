# Provenance and supported architectures

`tool-lock.json` records all release URLs, archive and executable SHA-256 digests,
source revisions, license identifiers, Python wheels, and native architecture maps.
Downloaded chart, Helm, and CoreDNS archives were independently checked against
the supplied expected SHA-256 values. The corresponding upstream Git tags were
resolved to the recorded commits with `git ls-remote`. The chart's appVersion is
1.14.7.

The legacy resolver is the Debian 12 package `dnsmasq-base 2.90-4~deb12u2` with the
eight library packages it links that the base image lacks. Each package is locked
per architecture by SHA-256, taken from the signed Debian package index, with two
download locations: the live Debian mirror and `snapshot.debian.org`, which keeps
the file after Debian supersedes it. The installed `/usr/sbin/dnsmasq` executable is
checked against a locked SHA-256 during the image build. The Debian source package
is recorded in the lock.

The starter Python 3.12.16 image digest was inspected as an OCI image index. Its
Linux AMD64 and Linux ARM64 manifests are explicitly recorded in the lock. That
inspection is packaging metadata, not proof of successful runtime execution.
`aarch64` selects ARM64 downloads; `x86_64` selects AMD64 downloads. Other
architectures are unsupported by this task package. The image installer checks
each downloaded archive or package and each extracted executable. Python
dependencies use hash-checked CPython 3.12 wheels for those architectures. No
installer runs during DNS diagnostics or verification.

Upstream code and chart remain under their original licenses. Apache-2.0 license
copies for CoreDNS, the Helm chart, and Helm appear in `upstream/`. dnsmasq is
distributed under GPL version 2 or 3; its Debian copyright file is
`upstream/Dnsmasq-COPYRIGHT`, and `upstream/dnsmasq-man.txt` is the manual page of
the pinned package rendered as plain text. Pinned CoreDNS README, plugin
documentation and `plugin.cfg` are vendored there with URL and checksum records in
the lock. PyYAML's MIT and dnslib's BSD license notices are installed with their
wheel metadata. Python and Debian retain their distribution notices. The legacy
configuration, policy, helpers, verifier, controls, and analysis are separate
task-author contributions. External documentation is reference material, not
additional instructions for the evaluated agent.
