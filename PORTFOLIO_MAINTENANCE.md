# Portfolio maintenance

- Edit the root `index.html` and shared `assets/portfolio.css`. Run `python3 tools/build_routes.py` and commit the five generated section pages and sitemap together. Previous `#/…` bookmarks still work.
- After publishing, run `python3 tools/check_portfolio.py`. It checks page descriptions, canonicals, the sitemap, case study links, project cards marked Live, public code links, and the approved contact destination. Retry timeouts before changing a project's status. Manually spot-check whether the demos still do what their descriptions promise; an HTTP 200 is not a feature test.
- For Android Chrome emulation: install Python Playwright and its Chromium browser, then run `python3 tools/test_mobile.py https://rammyjo.github.io/rammartinez/`. An optional second URL records a three-run mobile performance comparison. The contact popup is intercepted on purpose.
- For delivery verification, a trusted second Facebook account can open the site's Contact button, send a clearly marked test, and confirm it appears in Ram's inbox or Message Requests. Do not count the profile opening as message delivery. No private credentials are needed for routine site checks.
- Use only approved testimonials and public project screenshots without attendee, volunteer, or patient records.
