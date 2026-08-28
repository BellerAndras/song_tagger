import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt

from mutagen import File
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3, APIC, PictureType, ID3NoHeaderError
from mutagen.mp4 import MP4, MP4Cover

AUDIO_EXTENSIONS = {".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav"}

class MusicTagger(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Music Tagger")
        self.resize(600, 500)

        layout = QVBoxLayout(self)

        # Metadata
        row1 = QHBoxLayout()

        row1.addWidget(QLabel("Artist:"))
        self.artist = QLineEdit()
        row1.addWidget(self.artist)

        row1.addWidget(QLabel("Album:"))
        self.album = QLineEdit()
        row1.addWidget(self.album)

        row2 = QHBoxLayout()

        row2.addWidget(QLabel("Album artist:"))
        self.album_artist = QLineEdit()
        row2.addWidget(self.album_artist)

        row2.addWidget(QLabel("Genre:")) 
        self.genre = QLineEdit()  
        row2.addWidget(self.genre)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Release date:"))
        self.release_date = QLineEdit()
        self.release_date.setPlaceholderText("YYYY-MM-DD")
        row3.addWidget(self.release_date)

        row3.addWidget(QLabel("Title:"))
        self.title = QLineEdit()
        self.title.setPlaceholderText("Optional — only used for one song")
        row3.addWidget(self.title)

        layout.addLayout(row1)
        layout.addLayout(row2)
        layout.addLayout(row3)

        # Image path
        image_row = QHBoxLayout()
        self.image_path = QLineEdit()
        self.image_path.setPlaceholderText("Album/background image")
        image_row.addWidget(self.image_path)

        browse_image = QPushButton("Choose image")
        browse_image.clicked.connect(self.choose_image)
        image_row.addWidget(browse_image)
        layout.addLayout(image_row)

        # Songs
        layout.addWidget(QLabel("Songs — drag to reorder:"))

        self.songs = QListWidget()
        self.songs.setDragDropMode(QListWidget.InternalMove)
        self.songs.setDefaultDropAction(Qt.MoveAction)
        layout.addWidget(self.songs)

        buttons = QHBoxLayout()

        add = QPushButton("Add songs")
        add.clicked.connect(self.add_songs)
        buttons.addWidget(add)

        remove = QPushButton("Remove selected")
        remove.clicked.connect(self.remove_selected)
        buttons.addWidget(remove)

        clear = QPushButton("Clear all")
        clear.clicked.connect(self.clear_all)
        buttons.addWidget(clear)

        tag = QPushButton("Apply tags")
        tag.clicked.connect(self.apply_tags)
        buttons.addWidget(tag)

        layout.addLayout(buttons)

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose artwork", "", "Images (*.jpg *.jpeg *.png)"
        )
        if path:
            self.image_path.setText(path)

    def add_songs(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Choose songs", "",
            "Audio files (*.mp3 *.flac *.m4a *.ogg *.opus *.wav)"
        )

        for path in paths:
            self.songs.addItem(path)

    def remove_selected(self):
        for item in self.songs.selectedItems():
            self.songs.takeItem(self.songs.row(item))

    def clear_all(self):
        self.songs.clear()

    def set_mp3_cover(self, path, image):
        try:
            tags = ID3(path)
        except ID3NoHeaderError:
            tags = ID3()

        with open(image, "rb") as f:
            image_data = f.read()

        suffix = image.suffix.lower()

        if suffix in [".jpg", ".jpeg"]:
            mime = "image/jpeg"
        elif suffix == ".png":
            mime = "image/png"
        else:
            raise ValueError("Cover must be JPG, JPEG or PNG.")

        # Remove existing covers
        tags.delall("APIC")

        # Add new front cover
        tags.add(
            APIC(
                encoding=1,
                mime=mime,
                type=PictureType.COVER_FRONT,
                desc="Cover",
                data=image_data
            )
        )

        return tags


    def set_m4a_cover(self, path, image):
        with open(image, "rb") as f:
            image_data = f.read()

        suffix = image.suffix.lower()

        if suffix in [".jpg", ".jpeg"]:
            image_format = MP4Cover.FORMAT_JPEG
        elif suffix == ".png":
            image_format = MP4Cover.FORMAT_PNG
        else:
            raise ValueError("Cover must be JPG, JPEG or PNG.")

        audio = MP4(path)

        # Replace existing artwork
        audio["covr"] = [
            MP4Cover(
                image_data,
                imageformat=image_format
            )
        ]

        return audio

    def apply_tags(self):
        artist = self.artist.text().strip()
        album = self.album.text().strip()
        album_artist = self.album_artist.text().strip()
        genre = self.genre.text().strip()
        date = self.release_date.text().strip()
        title = self.title.text().strip()

        image = (
            Path(self.image_path.text())
            if self.image_path.text().strip()
            else None
        )

        if self.songs.count() == 0:
            QMessageBox.warning(
                self,
                "Missing data",
                "Add at least one song."
            )
            return

        if image and not image.exists():
            QMessageBox.warning(
                self,
                "Invalid artwork",
                "The selected artwork file does not exist."
            )
            return

        errors = []

        for index in range(self.songs.count()):
            path = Path(self.songs.item(index).text())

            try:
                extension = path.suffix.lower()

                # -------------------------
                # MP3
                # -------------------------
                if extension == ".mp3":
                    try:
                        audio = EasyID3(path)
                    except ID3NoHeaderError:
                        audio = EasyID3()
                        audio.save(path)
                        audio = EasyID3(path)

                    if artist:
                        audio["artist"] = artist

                    if album:
                        audio["album"] = album

                    if album_artist:
                        audio["albumartist"] = album_artist

                    if genre:
                        audio["genre"] = genre

                    if date:
                        audio["date"] = date

                    if title and self.songs.count() == 1:
                        audio["title"] = title

                    audio["tracknumber"] = str(index + 1)

                    # Save text metadata first
                    audio.save()

                    # Add artwork separately using ID3
                    if image:
                        tags = self.set_mp3_cover(path, image)
                        tags.save(path, v2_version=3)

                # -------------------------
                # M4A
                # -------------------------
                elif extension in [".m4a", ".mp4"]:
                    audio = MP4(path)

                    if artist:
                        audio["\xa9ART"] = [artist]

                    if album:
                        audio["\xa9alb"] = [album]

                    if album_artist:
                        audio["aART"] = [album_artist]

                    if genre:
                        audio["\xa9gen"] = [genre]

                    if date:
                        audio["\xa9day"] = [date]

                    if title and self.songs.count() == 1:
                        audio["\xa9nam"] = [title]

                    audio["trkn"] = [(index + 1, 0)]

                    if image:
                        with open(image, "rb") as f:
                            image_data = f.read()

                        suffix = image.suffix.lower()

                        if suffix in [".jpg", ".jpeg"]:
                            image_format = MP4Cover.FORMAT_JPEG
                        elif suffix == ".png":
                            image_format = MP4Cover.FORMAT_PNG
                        else:
                            raise ValueError(
                                "Cover must be JPG, JPEG or PNG."
                            )

                        audio["covr"] = [
                            MP4Cover(
                                image_data,
                                imageformat=image_format
                            )
                        ]

                    # Save everything once
                    audio.save()

                else:
                    errors.append(
                        f"{path.name}: unsupported format"
                    )

            except Exception as e:
                errors.append(
                    f"{path.name}: {type(e).__name__}: {e}"
                )

        if errors:
            QMessageBox.warning(
                self,
                "Completed with errors",
                "Some files could not be updated:\n\n"
                + "\n".join(errors)
            )
        else:
            QMessageBox.information(
                self,
                "Done",
                "Metadata, track numbers and artwork have been written."
            )

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MusicTagger()
    window.show()
    sys.exit(app.exec())