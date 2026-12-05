"""Exclusion between reconstructions, and publication that never replaces a target.

Two guarantees live here, and both state their platform limits exactly.

**Exclusion** (:class:`TargetLock`). One lock file per project name under
``<output_root>/.locks``, held through an OS advisory lock (``msvcrt.locking`` on
Windows, ``fcntl.flock`` elsewhere). The kernel drops the lock when the holding
process ends, so there is no PID file, no age heuristic and no lock stealing: a
lock that looks old is either held by a live process or already released.

**Publication** (:func:`publish_directory`). ``os.path.lexists`` refuses files,
directories, symlinks and *dangling* symlinks (``Path.exists`` follows links and
would miss the last one), and the rename itself is ``os.rename`` — never
``os.replace``, which would replace an empty directory on POSIX.

What is actually guaranteed:

* **Windows** (the platform this project runs on): ``MoveFileEx`` without
  ``REPLACE_EXISTING`` refuses *any* existing destination, so the no-clobber
  guarantee is atomic and does not depend on the preceding check at all.
* **POSIX**: ``rename(2)`` refuses a non-empty directory and any non-directory,
  but *replaces an empty destination directory*. No portable atomic no-clobber
  directory rename exists (``renameat2(RENAME_NOREPLACE)`` is Linux-only), so on
  POSIX the guarantee is: the lock excludes every other pipeline publisher, and
  the pre-check excludes everything that already exists; a foreign process that
  creates an **empty directory** inside the check/rename window could still have
  it replaced. That residual case is stated here rather than papered over.

Both failures are reported as data, never raised: a caller turns a conflict into
a deterministic result instead of a traceback.
"""

import errno
import os
from dataclasses import dataclass
from pathlib import Path

LOCK_DIRNAME = ".locks"


def lock_path(output_root, project_name) -> Path:
    """The per-target lock file for ``project_name`` under ``output_root``."""
    return Path(output_root) / LOCK_DIRNAME / f"{project_name}.lock"


class TargetLock:
    """An exclusive, non-blocking lock on one publication target.

    ``acquire()`` returns ``False`` instead of waiting: a second reconstruction of
    the same project is a conflict the caller reports, not a queue it joins.
    """

    def __init__(self, output_root, project_name):
        self.path = lock_path(output_root, project_name)
        self._fd = None

    def acquire(self) -> bool:
        """Take the lock, or return ``False`` if another holder has it."""
        if self._fd is not None:
            return True
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = os.open(str(self.path), os.O_CREAT | os.O_RDWR)
        try:
            if os.name == "nt":
                import msvcrt

                # Locking a zero-length file is allowed; lock byte 0 explicitly.
                msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(handle)
            return False
        self._fd = handle
        return True

    def release(self) -> None:
        """Release the lock; safe to call more than once, and never raises."""
        handle, self._fd = self._fd, None
        if handle is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                os.lseek(handle, 0, os.SEEK_SET)
                msvcrt.locking(handle, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            try:
                os.close(handle)
            except OSError:
                pass

    def __enter__(self):
        if not self.acquire():
            raise RuntimeError(f"{self.path} is held by another reconstruction")
        return self

    def __exit__(self, *_exc):
        self.release()
        return False


@dataclass(frozen=True)
class PublishOutcome:
    """Whether a staged project became the target, and why not."""

    ok: bool
    conflict: bool
    detail: str = ""


def publish_directory(staged, target) -> PublishOutcome:
    """Rename ``staged`` to ``target`` without replacing anything that exists.

    ``conflict`` means the target name is taken (now or by a race) and the caller
    must refuse; ``not ok and not conflict`` means the filesystem refused for
    another reason (cross-volume, permissions) and the run failed.
    """
    staged, target = Path(staged), Path(target)
    if os.path.lexists(target):
        return PublishOutcome(False, True, f"{target} already exists")
    try:
        os.rename(staged, target)
    except FileExistsError as error:
        return PublishOutcome(False, True, f"{target} appeared during publication: {error}")
    except OSError as error:
        conflict = getattr(error, "errno", None) in {errno.EEXIST, errno.ENOTEMPTY, errno.ENOTDIR}
        return PublishOutcome(False, conflict, str(error))
    return PublishOutcome(True, False, "")


__all__ = ["LOCK_DIRNAME", "PublishOutcome", "TargetLock", "lock_path", "publish_directory"]
