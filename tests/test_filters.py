from scraper.filters import matches, sort_key
from scraper.models import Listing


def make(**kwargs) -> Listing:
    base = dict(
        id="x1",
        source="test",
        title="Studio meublé lumineux",
        url="https://example.com/x1",
        price=1100,
        surface=21,
        rooms=1,
        furnished=True,
        postal_code="75009",
    )
    base.update(kwargs)
    return Listing(**base)


def test_perfect_listing_matches_with_p1_priority():
    l = make()
    assert matches(l)
    assert l.priority == "P1"
    assert "Surface idéale" in l.flags


def test_rejects_over_budget():
    assert not matches(make(price=1201))


def test_rejects_unknown_price_or_surface():
    assert not matches(make(price=None))
    assert not matches(make(surface=None))


def test_rejects_too_small():
    assert not matches(make(surface=17.5))


def test_rejects_t2():
    assert not matches(make(rooms=2))


def test_studio_keyword_when_rooms_unknown():
    assert matches(make(rooms=None, title="Studio meublé 9e"))
    assert not matches(make(rooms=None, title="Bel appartement meublé"))


def test_furnished_mandatory():
    assert not matches(make(furnished=False))
    assert not matches(make(furnished=None, title="Studio 9e", description=""))
    assert matches(make(furnished=None, title="Studio meublé 9e"))


def test_rejects_outside_zones():
    assert not matches(make(postal_code="75019"))
    assert not matches(make(postal_code=""))


def test_priorities():
    p2 = make(postal_code="75005")
    alt = make(postal_code="92300")
    assert matches(p2) and p2.priority == "P2"
    assert matches(alt) and alt.priority == "ALT"


def test_availability_flag():
    l = make(description="Disponible fin août 2026, idéal étudiant")
    assert matches(l)
    assert "Dispo fin août / sept. mentionnée" in l.flags


def test_sort_p1_first_then_cheapest():
    a = make(postal_code="75005", price=900)
    b = make(postal_code="75009", price=1100)
    c = make(postal_code="75009", price=1000)
    for l in (a, b, c):
        matches(l)
    assert sorted([a, b, c], key=sort_key) == [c, b, a]
