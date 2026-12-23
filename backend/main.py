from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
from routers import auth_routes
from routers import readings_routes
from routers import struggle_routes
from routers.bible_routes import router as bible_router
import models
from novena_release import novenas_enabled, APPROVED_NOVENA_EDITIONS

# Conditional import registers the model before create_all only on release.
if novenas_enabled():
    from routers.novena_routes import make_router as make_novena_router
from saved_saints_migration import ensure_saved_saint_favorite
from routers.journal_routes import router as journal_router
from routers.user_routes import router as user_router
from routers.saints_feasts_routes import router as saints_feasts_router
from routers.prayer_days_routes import router as prayer_days_router
from routers.daily_routine_routes import router as daily_routine_router
from routers.prayer_intentions_routes import router as prayer_intentions_router
from routers.my_saints_routes import router as my_saints_router


Base.metadata.create_all(bind=engine)
ensure_saved_saint_favorite(engine)

app = FastAPI()

# The reset link's domain comes from FRONTEND_URL on the backend service,
# which is a different setting than API_URL in frontend/src/config.js. If
# those two ever disagree, the reset page loads on a domain the browser
# then refuses to let call the API, and the browser reports the blocked
# request as a generic fetch failure.
#
# allow_origin_regex covers every Railway subdomain, so a domain rename or
# a stale FRONTEND_URL no longer breaks the app. Auth is bearer-token
# based, not cookie based, so this is not widening a session attack
# surface. Tighten to an explicit list once the domain is final.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://djzcommune.up.railway.app",
    ],
    allow_origin_regex=r"https://.*\.up\.railway\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Refresh-Token"],
)

app.include_router(auth_routes.router)
app.include_router(readings_routes.router)
app.include_router(struggle_routes.router)
app.include_router(bible_router)
app.include_router(journal_router)
app.include_router(user_router)
app.include_router(prayer_days_router)
app.include_router(daily_routine_router)
app.include_router(prayer_intentions_router)
app.include_router(my_saints_router)
app.include_router(saints_feasts_router)
if novenas_enabled():
    app.include_router(make_novena_router(APPROVED_NOVENA_EDITIONS))


@app.get("/")
def root():
    return {"message": "Catholic Companion API is running"}