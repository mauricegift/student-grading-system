# Contributing

Thanks for your interest in improving the University Student Grading System. Contributions of bug fixes, tests, documentation, and focused feature improvements are welcome.

## Before you start

- For a substantial change, open an issue first to discuss the intended behavior and scope.
- Search existing issues and pull requests before reporting a duplicate.
- Never include real student records, personal data, credentials, or production configuration in issues, tests, commits, or pull requests. Use synthetic data.

## Set up the project

The project requires Python 3.12 or newer. Create a virtual environment and install dependencies:

```bash
make install
```

The test suite uses an isolated in-memory SQLite database. Run it before submitting changes:

```bash
make test
```

For changes that require the application locally, configure a development database using `.env.example` as a template, then apply migrations and run the API:

```bash
cp .env.example .env
# Edit .env with your local database settings; do not commit this file.
make migrate
make run
```

## Make your changes

- Create a focused branch for your change.
- Follow the existing Python and FastAPI patterns, and keep lines within the configured 100-character limit where practical.
- Add or update tests for changed behavior, including relevant validation and error cases.
- If you change the database schema, include an Alembic migration and update any affected setup or deployment documentation.
- Update the README or other documentation when commands, API behavior, configuration, or deployment steps change.
- Keep commits focused and use clear messages, such as `fix: validate imported marks` or `docs: clarify local setup`.

## Submit a pull request

Before opening a pull request:

1. Run `make test` and report the result.
2. Review the diff for unrelated changes, generated files, secrets, and real personal data.
3. Explain the problem and solution, note any behavior or API changes, and list relevant tests.
4. Call out database migrations or configuration changes and include setup instructions if needed.

Pull requests should be focused and ready for review. Be constructive and respectful when discussing feedback; maintainers may request revisions before merging.

## Reporting security issues

Please do not publish exploitable security vulnerabilities or sensitive data in a public issue. Contact the repository owner privately through GitHub to coordinate a responsible disclosure.
