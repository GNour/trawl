import trawl


def test_package_has_version():
    assert isinstance(trawl.__version__, str)
    assert trawl.__version__
