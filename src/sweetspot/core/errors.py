# SPDX-License-Identifier: GPL-3.0-only
"""Expected failures. The UI translates the message key."""


class SweetspotError(Exception):
    """Base class for failures the user can understand and act on."""

    def __init__(self, message_key: str, **params: object) -> None:
        super().__init__(message_key)
        self.message_key = message_key
        self.params = params


class ImportRejectedError(SweetspotError):
    """The file is invalid or outside the scope of the app."""


class DuplicateActivityError(SweetspotError):
    """This exact file is already in the library."""


class ImportFailedError(SweetspotError):
    """A valid file could not be saved. Nothing was added to the library."""


class ActivityNotFoundError(SweetspotError):
    """The activity is no longer in the library."""


class InvalidActivityError(SweetspotError):
    """The values typed by the user cannot be saved."""


class DeleteFailedError(SweetspotError):
    """The activity could not be deleted and is still in the library."""


class SettingsError(SweetspotError):
    """The settings file exists but cannot be used."""


class BackupError(SweetspotError):
    """Backup or restore failed."""


class ActivityFileError(SweetspotError):
    """The stored file of an activity is missing, changed or unreadable."""


class DatabaseDamagedError(SweetspotError):
    """The database file cannot be used. A backup can be restored."""


class DatabaseNewerError(SweetspotError):
    """The database was made by a newer version of the app."""


class LibraryFolderError(SweetspotError):
    """The activity folder could not be changed. The old one stays in use."""


class MapDataError(SweetspotError):
    """A downloaded map tile could not be read."""


class InvalidEquipmentError(SweetspotError):
    """A bike or maintenance value that makes no sense."""


class AssistantError(SweetspotError):
    """The AI could not be set up or did not answer."""


class ImageError(SweetspotError):
    """A picture could not be added or removed."""


class InvalidWorkoutError(SweetspotError):
    """A workout without a name or with impossible blocks."""
