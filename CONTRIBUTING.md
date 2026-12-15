# Contributing

Contributions that improve reliability, documentation,
security and resource efficiency are welcome.

## Development Workflow

1. Read AGENTS.md and the engineering documentation.
2. Create a focused development branch.
3. Make one logical change at a time.
4. Add or update relevant automated tests.
5. Run the complete test suite.
6. Update documentation and describe known limitations.
7. Submit a pull request with clear acceptance evidence.

## Testing

Run from the repository root:

    python -m unittest discover -s tests

Preserve existing project behavior and use synthetic fixtures.

## Contribution Rules

- Do not commit generated videos or downloaded media.
- Do not include credentials or private information.
- Respect third-party licensing requirements.
- Avoid unnecessary dependencies.
- Do not claim commercial clearance without evidence.
- Keep Windows low-memory compatibility.
