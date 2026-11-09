# Git storage

Git stores binary files without converting them to text patches.
A binary diff does not normally corrupt a file.
This repository adds explicit rules to preserve asset bytes and prevent automatic text merges.

## Files in this commit

The final Blender environment, wind model, photographic setup, material libraries and selected renders use Git LFS.
CAD-GIT snapshot packages and registered binary assets also use LFS.
Their manifests, settings, scripts and documentation remain ordinary Git text files.

Intermediate native files, duplicate USD exports, preview renders and downloaded GIS caches stay local and ignored.
Immutable CAD-GIT history remains in the repository.
Source URLs and rebuild scripts provide the route to the external geographic downloads.

## Binary handling

The root `.gitattributes` uses `filter=lfs diff=lfs merge=binary -text` for asset formats.
The nested CAD-GIT attributes use matching rules.

- `filter=lfs` stores the asset in LFS and commits a small pointer.
- `diff=lfs` shows LFS information during review.
- `merge=binary` leaves an asset conflict for an explicit version choice.
- `-text` prevents line-ending conversion.

Do not edit an LFS pointer as if it were the model.
Do not edit immutable CAD-GIT manifests or archived payloads to resolve an asset conflict.
Keep both candidate files when a design needs review, then capture the chosen result as a new version.

## Clone and check

Install Git LFS before working with the assets:

```sh
git lfs install
git clone https://github.com/range-et/le-boat.git
cd le-boat
git lfs pull
git lfs fsck
```

The Pages workflow checks out LFS files before it builds the journal.
The repository-local pre-push hook uploads required LFS objects during a future push.
A local commit does not establish that the remote contains those objects.

CAD-GIT verifies the hashes of its snapshot packages and library assets.
The initial Git commit also received a checkout round-trip check against the original working-file hashes.
These checks detect byte changes. They do not certify geometry, materials or CFD results.
