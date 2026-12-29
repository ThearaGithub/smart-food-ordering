# Technology logos

White rounded tiles for the stack named in Chapter 3 and the README. Each tile is
256 x 256 PNG, sourced from [Simple Icons](https://simpleicons.org) through
`cdn.simpleicons.org` and rendered locally. Product names and logos are trademarks
of their respective owners.

The tiles are used directly in the README table. `scripts/build_report_figures.py`
combines them into `docs/report/figures/tech-stack.png` for the report and slides.
SQLite is included because the local development server and the test suite use it;
the deployed application uses Supabase PostgreSQL only.
