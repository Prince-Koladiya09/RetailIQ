# Local execution
Use Python 3.12 and a Next client. SQL migrations run in lexical order during setup. SQLite supports isolated demos without services. PostgreSQL supports shared workers. Use a durable SQL queue to avoid a second delivery transaction. Restore a backup to reverse migrations.
