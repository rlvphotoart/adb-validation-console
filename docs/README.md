# docs

## Overview
Project documentation. The only code under this directory is the design-direction tooling. `screenshots/` holds the README preview images and their provenance note; it has no code. `USAGE.md` covers setup, features, the Windows build and known limits. `CODE-CONTRACT.md` is the code-verified contract for agents and maintainers.

## Subdirectories & Boundaries
- `design-direction`: [./design-direction/README.md](./design-direction/README.md) - Design proposals (audit, three visual directions, mockups) and the `_tools/` scripts that regenerate the mockups and print contrast figures. Design work only; the application does not import anything from here.
