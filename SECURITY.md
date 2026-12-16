# Security

## Report a problem privately

Use [GitHub’s private vulnerability report form](https://github.com/ParkPawapon/kmutt-bangmod-3d/security/advisories/new). Include the release or commit, the affected file, the environment and what happened. Remove credentials and personal data from any attachments. Keep security reports out of public issues and pull requests.

## Verify a download

Get the archives and `SHA256SUMS.txt` from the [same release](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases). Compare the SHA-256 digest of each archive you downloaded with its entry before extracting it. For the full archive, use one of these commands.

| Environment | Command |
| --- | --- |
| PowerShell | `Get-FileHash -Algorithm SHA256 .\kmutt-bangmod-3d.zip` |
| Linux | `sha256sum kmutt-bangmod-3d.zip` |
| macOS | `shasum -a 256 kmutt-bangmod-3d.zip` |

A matching checksum confirms that your copy matches the published file. For a separate check, compare it with the digest GitHub displays on the release page.

## Open project files

- Keep automatic script execution disabled when opening Blender files. The supplied scene needs no embedded scripts, linked libraries or external textures.
- Review Python scripts and dependency changes before running them. The GLBs can be viewed without installing Python. The build tools need no account, tokens or API keys.
- When inspecting changes from a fork, use an isolated checkout and a fresh virtual environment. Install the wheels using the hashes in [requirements.txt](requirements.txt).
- For local builds, write drafts and private references to the ignored `dist/` folder and review the staged files before committing.
