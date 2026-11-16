"""Local, controlled websites used by the site-inspection test suite.

Deterministic extraction and security tests must not depend on a third-party site
being up, fast and unchanged, so the suite serves its own pages from loopback
addresses and drives the inspector against them. The address policy is opted in
explicitly (``AddressPolicy(allow_loopback=True)``) for these fixtures -- one test
exists purely to prove that the same fixture is refused without that opt-in.
"""
