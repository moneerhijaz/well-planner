# Publication review

The current tracked files were checked for absolute workspace/home paths,
personal hostnames, private LAN addresses, common credential patterns, and PNG
text/EXIF metadata. No credentials or absolute local paths were found in that
scan. This is a targeted review, not a guarantee that every possible secret can
be detected.

Host-specific Vite configuration now comes from `DRILLPATH_ALLOWED_HOSTS` in an
ignored environment file. Documentation uses generic local setup instructions.
Ignore rules cover environment files, private-key formats, editor state, logs,
databases, virtual environments, and generated output. PNG files contained no
text or EXIF metadata chunks.

## Publication history

The repository was prepared for publication as a single clean root commit using
GitHub no-reply author and committer attribution. Earlier development history
contained machine-specific details and real email attribution. Replacing the
published branch removes that history from the branch; it cannot guarantee
removal from previously fetched copies, caches, or retained GitHub objects.
