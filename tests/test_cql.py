import pytest

from epo_ops_cli.core import cql
from epo_ops_cli.core.client import UnverifiedParameterError


def test_validate_passes_known_fields():
    expr = 'ti="ice maker" AND pa=nestec'
    assert cql.validate(expr) == expr


def test_validate_rejects_unknown_field():
    with pytest.raises(UnverifiedParameterError):
        cql.validate("abs=coffee")


def test_validate_rejects_broken_field():
    with pytest.raises(UnverifiedParameterError):
        cql.validate("desc=coffee")


def test_validate_rejects_near_operator():
    with pytest.raises(UnverifiedParameterError):
        cql.validate("ti=coffee NEAR pa=nestec")


def test_term_quotes_multiword():
    assert cql.term("ti", "ice maker") == 'ti="ice maker"'


def test_term_keeps_wildcard_unquoted():
    assert cql.term("ti", "spher*") == "ti=spher*"


def test_within_date():
    assert cql.within_date("pd", "2020") == 'pd within "2020"'


def test_proximity():
    assert cql.proximity("ti", "ice", "ti", "sphere") == 'ti="ice" prox/distance<=3 ti=sphere'


def test_build_joins_with_and():
    assert cql.build("ti=ice", "pa=lg") == "ti=ice AND pa=lg"


def test_retryable_field_warns_but_passes(capsys):
    assert cql._field_check("ex") == "ex"
    assert "500" in capsys.readouterr().err


@pytest.mark.parametrize("expr", [
    'ti="near field communication" AND pa=acme',
    'txt="ratio abs=42" OR ti="NEAR"',
    r'ti="the \"near\" field" AND ab=coil',
])
def test_validate_leaves_quoted_terms_untouched(expr):
    assert cql.validate(expr) == expr


@pytest.mark.parametrize("expr", [
    'ti="near field" AND abs=coil',
    'ti="coil" NEAR pa=acme',
    'ti="unterminated',
    'ti="coil" AND madeupfield=value',
])
def test_validate_checks_syntax_outside_quotes(expr):
    with pytest.raises(UnverifiedParameterError):
        cql.validate(expr)


def test_validate_does_not_warn_for_retryable_field_inside_quotes(capsys):
    cql.validate('txt="rate ex=0.1"')
    assert not capsys.readouterr().err
