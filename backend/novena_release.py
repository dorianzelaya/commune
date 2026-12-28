"""Release gate; authorization and reviewed editions both required."""
NOVENA_RELEASE_AUTHORIZED = False
APPROVED_NOVENA_EDITIONS = (("st-joseph-seven-sorrows-joys-raccolta", "raccolta-1910-en-1860-es-v1"), ("holy-spirit-veni-creator", "caswall-1849-gonzalez-1796-v1"), ("sacred-heart-offering", "raccolta-1857-en-1860-es-v1"))

def novenas_enabled():
    return (NOVENA_RELEASE_AUTHORIZED is True and bool(APPROVED_NOVENA_EDITIONS)
            and all(isinstance(p, tuple) and len(p) == 2 and all(isinstance(v, str) and v for v in p) for p in APPROVED_NOVENA_EDITIONS)
            and len(set(APPROVED_NOVENA_EDITIONS)) == len(APPROVED_NOVENA_EDITIONS))
