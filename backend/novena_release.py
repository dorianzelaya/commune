"""Closed release gate; authorization and reviewed editions both required."""
NOVENA_RELEASE_AUTHORIZED = False
APPROVED_NOVENA_EDITIONS = ()

def novenas_enabled():
    return (NOVENA_RELEASE_AUTHORIZED is True and bool(APPROVED_NOVENA_EDITIONS)
            and all(isinstance(p, tuple) and len(p) == 2 and all(isinstance(v, str) and v for v in p) for p in APPROVED_NOVENA_EDITIONS)
            and len(set(APPROVED_NOVENA_EDITIONS)) == len(APPROVED_NOVENA_EDITIONS))
