![the word 'drover' in pink letters. The o is a circle with an arrow extending to the top right](static/img/drover_full.png)
# Drover - Group communication for all the ways we get together
A project of [Kathleen Burnett](mailto:kathleen@droverapp.org)

Drover is an open source messaging and planning tool for groups of all kinds. The premise is simple. Group chats suck. Enterprise tools are too expensive. Drover is meant to help people get together in real life at events, meetings, clubs, trips, whatever, and put their phones away, knowing the information they need will be easy to find.

More information and newsletter signup is available at [www.droverapp.org](https://droverapp.org/)

[A hosted version can be seen here.](https://drover-c2b7334ee3ef.herokuapp.com/)

## Installation (to run locally)

- Ensure you have [uv](https://astral.sh/uv).
- Run `uv sync`
- Run `uv run python3 manage.py migrate`
- RUN `uv run python3 manage.py collectstatic`
- Run `uv run python3 manage.py runserver`
- Open http://localhost:8000

## Time zones

All datetimes are stored in UTC. Event wall times entered in the form are interpreted in the **group's timezone**: the browser's IANA timezone (via `Intl.DateTimeFormat().resolvedOptions().timeZone`) is saved on the group when it is created or edited (hidden `timezone` form field, auto-filled by JS). If the group has no timezone set, the **acting user's** timezone is used (also auto-detected from the browser and synced to the user record via the `django_timezone` cookie); if that is missing or invalid, `TIME_ZONE` (UTC) is used. Event times are displayed in the same effective timezone, so every member sees the wall time as entered, regardless of their own location.

Known limitations of this approach:

- **Browser auto-detect only.** There is no UI to pick a timezone manually. With JavaScript disabled or cookies blocked, the timezone falls back to the user's stored value, then to UTC.
- **Group timezone = last editor's browser timezone.** It is set from the browser of whoever creates or edits the group — it is *not* derived from the venue address/coordinates, and any admin editing the group from a different timezone will overwrite it.
- **One timezone per group.** Members in other timezones see the event wall time, not a conversion to their local time.
- **Cookie is per-browser, last write wins.** The `django_timezone` cookie syncs to `user.timezone` on any authenticated request; using multiple browsers/devices makes the most recent one the stored user timezone.
- **Invalid timezone strings are silently ignored** (fall back to the next option); they are not surfaced as form errors.
- **Pre-existing rows were not migrated.** Events created before this change were stored as UTC wall times; they now render in the effective timezone and may appear shifted for non-UTC users.
- **`Group.timezone` is empty for existing groups** until the group is next saved from a browser, so existing groups fall back to each acting user's timezone until then.

## Deploying

This release deletes and regenerates the entire migration history, so an
existing database cannot be upgraded in place. `manage.py migrate` runs in
Heroku's release phase (see `heroku.yml`) before a new release serves
traffic: against a pre-cutover database it aborts with a schema error,
Postgres rolls the failed migration back, and the previous release keeps
running with the old schema untouched. Plan the cutover explicitly — dump
anything you need (`heroku pg:dump`), then `heroku pg:reset DATABASE_URL`
and redeploy. Local databases created before the cutover need the same
treatment: `make db-reset`.

## Want to contribute?

Yes, please! I'm in the process of putting together a proper roadmap and issues tracker and the like, but help is definitely appreciated. Even if you can't contribute code but have ideas for features you'd like to see or problems you'd like solved, I'm all ears.

Have a bug or other problem you'd like me to take a look at? [You can share it here.](https://form.jotform.com/260016845821050)

For code contributions, quick bug fixes are fine via PR here. If you're interested in contributing more, such as adding a feature or helping to get this set up as a mobile app, please [reach out via email](mailto:kathleen@anywhere-league.com) to let me know what you'd like to do.

## Licences

Drover is under the GNU AGPLv3 license. 

If you like what we're doing and want to make it better, please help make it better for everyone.
