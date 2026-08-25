import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt
from mutagen import File

AUDIO_EXTENSIONS = {".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav"}

class MusicTagger(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Music Tagger")
        self.resize(600, 500)

        layout = QVBoxLayout(self)

        # Metadata
        row = QHBoxLayout()
        row.addWidget(QLabel("Artist:"))
        self.artist = QLineEdit()
        row.addWidget(self.artist)

        row.addWidget(QLabel("Album:"))
        self.album = QLineEdit()
        row.addWidget(self.album)

        row.addWidget(QLabel("Release date:"))
        self.release_date = QLineEdit()
        self.release_date.setPlaceholderText("YYYY-MM-DD")
        row.addWidget(self.release_date)
        
        layout.addLayout(row)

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

    def apply_tags(self):
        artist = self.artist.text().strip()
        album = self.album.text().strip()
        date = self.release_date.text().strip()
        image = Path(self.image_path.text()) if self.image_path.text() else None

        if not artist:
            QMessageBox.warning(self, "Missing data", "Enter an artist.")
            return

        if not album:
            QMessageBox.warning(self, "Missing data", "Enter an album.")
            return

        if self.songs.count() == 0:
            QMessageBox.warning(self, "Missing data", "Add at least one song.")
            return

        # This example writes common tags. Artwork handling is deliberately
        # omitted here because it differs between MP3/FLAC/M4A/OGG.
        for index in range(self.songs.count()):
            path = Path(self.songs.item(index).text())
            audio = File(path, easy=True)

            if audio is None:
                continue

            audio["artist"] = artist
            audio["album"] = album
            audio["date"] = date
            audio["tracknumber"] = str(index + 1)
            audio.save()

        QMessageBox.information(
            self, "Done",
            "Metadata and track numbers have been written."
            + ("\nArtwork selected: " + str(image) if image else "")
        )

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MusicTagger()
    window.show()
    sys.exit(app.exec())