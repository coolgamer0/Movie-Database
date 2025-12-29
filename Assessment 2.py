import tkinter as tk
from tkinter import messagebox, filedialog, ttk
from PIL import Image, ImageTk
import sqlite3
import os
import shutil


conn = sqlite3.connect("movies.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    genre TEXT,
    poster TEXT,
    rating INTEGER
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS favorites (
    username TEXT,
    movie_id INTEGER
)
""")

cur.execute("INSERT OR IGNORE INTO users VALUES ('admin','1234')")
conn.commit()

CURRENT_USER = "admin"


class LoginScreen:
    def __init__(self, root):
        self.root = root
        root.title("Movies Login")
        root.geometry("400x400")
        root.configure(bg="#141414")

        tk.Label(root, text="Movies",
                fg="#E50914", bg="#141414",
                font=("Arial", 32, "bold")).pack(pady=40)

        self.user = tk.Entry(root, font=("Arial", 14))
        self.user.pack(pady=10)
        self.user.insert(0, "admin")

        self.pwd = tk.Entry(root, font=("Arial", 14), show="*")
        self.pwd.pack(pady=10)
        self.pwd.insert(0, "1234")

        tk.Button(
            root, text="Sign In",
            bg="#E50914", fg="white",
            font=("Arial", 14),
            width=15,
            command=self.login
        ).pack(pady=30)

    def login(self):
        cur.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (self.user.get(), self.pwd.get())
        )
        if cur.fetchone():
            self.root.destroy()
            main_app()
        else:
            messagebox.showerror("Error", "Invalid login")

class AddMovieWindow:
    def __init__(self, parent, on_added):
        self.on_added = on_added
        self.poster_path = None
        self.poster_preview = None

        self.win = tk.Toplevel(parent)
        self.win.title("Add Movie")
        self.win.geometry("400x550")
        self.win.configure(bg="#141414")

        tk.Label(self.win, text="Add Movie",
                fg="white", bg="#141414",
                font=("Arial", 18, "bold")).pack(pady=10)

        self.title_entry = self.make_entry("Title")

        tk.Label(self.win, text="Genre", fg="white", bg="#141414").pack()
        self.genre_box = ttk.Combobox(
            self.win,
            values=["Action", "Sci-Fi", "Adventure"],
            state="readonly"
        )
        self.genre_box.pack(pady=5)
        self.genre_box.current(0)

        self.rating_entry = self.make_entry("Rating (1–5)")

        tk.Button(
            self.win, text="Choose Poster",
            bg="#E50914", fg="white",
            command=self.choose_poster
        ).pack(pady=10)

        self.preview_label = tk.Label(self.win, bg="#141414")
        self.preview_label.pack(pady=10)

        tk.Button(
            self.win, text="Add Movie",
            bg="#E50914", fg="white",
            command=self.save_movie
        ).pack(pady=20)

    def make_entry(self, label):
        tk.Label(self.win, text=label, fg="white", bg="#141414").pack()
        e = tk.Entry(self.win, width=30)
        e.pack(pady=5)
        return e

    def choose_poster(self):
        file = filedialog.askopenfilename(
            filetypes=[("Images", "*.png *.jpg *.jpeg")]
        )
        if file:
            self.poster_path = file
            img = Image.open(file).resize((140, 180))
            self.poster_preview = ImageTk.PhotoImage(img)
            self.preview_label.config(image=self.poster_preview)

    def save_movie(self):
        if not self.poster_path:
            messagebox.showerror("Error", "Choose a poster")
            return

        try:
            rating = int(self.rating_entry.get())
            if rating < 1 or rating > 5:
                raise ValueError
        except:
            messagebox.showerror("Error", "Rating must be 1–5")
            return

        os.makedirs("posters", exist_ok=True)
        filename = os.path.basename(self.poster_path)
        shutil.copy(self.poster_path, os.path.join("posters", filename))

        cur.execute(
            "INSERT INTO movies VALUES (NULL,?,?,?,?)",
            (
                self.title_entry.get(),
                self.genre_box.get(),
                filename,
                rating
            )
        )
        conn.commit()

        self.on_added()
        self.win.destroy()


class NetflixApp:
    def __init__(self, root):
        self.root = root
        root.title("Movies")
        root.geometry("1200x650")
        root.configure(bg="#141414")

        self.images = {}
        self.show_favorites = False

        header = tk.Frame(root, bg="#141414")
        header.pack(fill="x")

        tk.Label(header, text="Movies",
                fg="#E50914", bg="#141414",
                font=("Arial", 26, "bold")).pack(side="left", padx=20)

        tk.Button(
            header, text="Home",
            bg="#E50914", fg="white",
            command=self.go_home
        ).pack(side="left", padx=5)

        self.search_entry = tk.Entry(header, width=18)
        self.search_entry.pack(side="left", padx=5)

        self.genre_filter = ttk.Combobox(
            header,
            values=["All", "Action", "Sci-Fi", "Adventure"],
            state="readonly",
            width=12
        )
        self.genre_filter.pack(side="left")
        self.genre_filter.current(0)

        self.genre_filter.bind("<<ComboboxSelected>>",
                            lambda e: self.genre_changed())

        tk.Button(
            header, text="Search",
            bg="#E50914", fg="white",
            command=self.reload
        ).pack(side="left", padx=5)

        tk.Button(
            header, text="Favorites",
            bg="#E50914", fg="white",
            command=self.toggle_favorites
        ).pack(side="right", padx=10)

        tk.Button(
            header, text="Add Movie",
            bg="#E50914", fg="white",
            command=lambda: AddMovieWindow(root, self.movie_added)
        ).pack(side="right")

        self.canvas = tk.Canvas(root, bg="#141414")
        self.canvas.pack(fill="both", expand=True)

        self.frame = tk.Frame(self.canvas, bg="#141414")
        self.canvas.create_window((0, 0), window=self.frame, anchor="nw")

        self.reload()

    def genre_changed(self):
        self.show_favorites = False
        self.reload()

    def movie_added(self):
        self.show_favorites = False
        self.search_entry.delete(0, tk.END)
        self.genre_filter.current(0)
        self.reload()

    def go_home(self):
        self.movie_added()

    def toggle_favorites(self):
        self.show_favorites = not self.show_favorites
        self.reload()

    def reload(self):
        for w in self.frame.winfo_children():
            w.destroy()

        search = self.search_entry.get()
        genre = self.genre_filter.get()

        if self.show_favorites:
            cur.execute("""
                SELECT movies.* FROM movies
                JOIN favorites ON movies.id = favorites.movie_id
                WHERE favorites.username=?
            """, (CURRENT_USER,))
            movies = cur.fetchall()

            tk.Label(
                self.frame, text="Favorites",
                fg="white", bg="#141414",
                font=("Arial", 20, "bold")
            ).pack(anchor="w", padx=20)

            row = tk.Frame(self.frame, bg="#141414")
            row.pack(anchor="w", padx=20)

            for m in movies:
                self.movie_tile(row, m)
            return

        query = "SELECT * FROM movies WHERE title LIKE ?"
        params = [f"%{search}%"]

        if genre != "All":
            query += " AND genre=?"
            params.append(genre)

        cur.execute(query, params)
        movies = cur.fetchall()

        if not movies:
            tk.Label(
                self.frame, text="No movies found",
                fg="gray", bg="#141414",
                font=("Arial", 14)
            ).pack(pady=40)
            return

        row = tk.Frame(self.frame, bg="#141414")
        row.pack(anchor="w", padx=20, pady=20)

        for m in movies:
            self.movie_tile(row, m)

    def movie_tile(self, parent, movie):
        mid, title, genre, poster, rating = movie

        tile = tk.Frame(parent, bg="#1F1F1F", width=150)
        tile.pack(side="left", padx=10)

        img = Image.open(os.path.join("posters", poster)).resize((140, 180))
        photo = ImageTk.PhotoImage(img)
        self.images[mid] = photo

        tk.Label(tile, image=photo, bg="#1F1F1F").pack()
        tk.Label(tile, text="⭐" * rating,
                fg="gold", bg="#1F1F1F").pack()
        tk.Label(tile, text=title,
                fg="white", bg="#1F1F1F",
                wraplength=140).pack()

        tk.Button(
            tile, text="Favorite",
            bg="#E50914", fg="white",
            font=("Arial", 8),
            command=lambda: self.add_favorite(mid)
        ).pack(pady=5)

    def add_favorite(self, movie_id):
        cur.execute(
            "SELECT * FROM favorites WHERE username=? AND movie_id=?",
            (CURRENT_USER, movie_id)
        )
        if cur.fetchone():
            cur.execute(
                "DELETE FROM favorites WHERE username=? AND movie_id=?",
                (CURRENT_USER, movie_id)
            )
        else:
            cur.echatxecute(
                "INSERT INTO favorites VALUES (?,?)",
                (CURRENT_USER, movie_id)
            )
        conn.commit()
        self.reload()

def main_app():
    root = tk.Tk()
    NetflixApp(root)
    root.mainloop()

if __name__ == "__main__":
    root = tk.Tk()
    LoginScreen(root)
    root.mainloop()
