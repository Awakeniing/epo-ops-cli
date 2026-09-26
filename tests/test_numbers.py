from epo_ops_cli.core.numbers import bulk_body, dotted, strip_kind


def test_strip_kind():
    assert strip_kind("EP4812009A1") == "EP4812009"
    assert strip_kind("CN122294971A") == "CN122294971"
    assert strip_kind("US2020158394A1") == "US2020158394"


def test_strip_kind_tolerates_dots_and_case():
    assert strip_kind("ep.1000000.a1") == "EP1000000"


def test_dotted():
    assert dotted("EP1000000A1") == "EP.1000000.A1"


def test_bulk_body():
    assert bulk_body(["EP1000000A1", "CN122294971A"]) == "(EP1000000)\n(CN122294971)"
