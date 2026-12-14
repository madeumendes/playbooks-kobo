# Play Books to Kobo

Copies the EPUB and PDF files you uploaded to Google Play Books onto a Kobo e-reader, over USB. It skips the books that are already on the Kobo (unless you ask for one again), the duplicates in your Play Books library, and any book you put on a "don't send" list.

[Versão em português](README.pt.md)

![The window: your Play Books library, categories and what is on the Kobo](docs/screenshot.png)

## What it does, and what it does not

- It works with the books **you uploaded** to Play Books: your own EPUB and PDF files, without DRM.
- Books bought on Google Play usually come with Adobe DRM, which needs Adobe Digital Editions; the program skips books with DRM.
- It never removes DRM and never deletes anything from the Kobo. New books go into a `Play Books` folder on the Kobo.
- It connects only to Google. Your library list, your authorization and your settings stay on your computer.

Kobo e-readers cannot read Play Books directly, and Kobo's own Google Drive sync exists only on some models (Forma, Sage, Elipsa, Elipsa 2E, Libra Colour, and Clara Colour or Clara BW with a Kobo Stack subscription). This program works with any Kobo that shows up as a USB drive.

## What you need

- **Python 3.10 or newer.** The program uses only Python's standard library, so there is nothing to install with pip. On Windows, install Python from python.org and tick "Add python.exe to PATH" during the installation. On macOS and Linux the command is usually `python3`: type it wherever this guide says `python`.
- **A Kobo e-reader** and its USB cable.
- **A Google account** with books uploaded to Play Books.

It has been used on Windows 11 with a Kobo Clara 2E. On macOS and Linux it looks for the Kobo under `/Volumes`, `/media` and `/run/media`; its tests pass on both, but it has not been used there with a real Kobo yet.

## Setup (about 15 minutes, once)

### 1. Get the program

On GitHub, click **Code > Download ZIP** and unzip it into a folder of your choice, or clone the repository with git.

Some steps use a terminal open in that folder:
- Windows: open the folder in File Explorer, type `cmd` in the address bar and press Enter.
- macOS and Linux: open Terminal, type `cd ` (with a space), drag the folder into the window and press Enter.

### 2. Create your own Google credential

The only way for a program to read your Play Books library is Google's Books API, and every person needs their own credential for it. It is free and needs no credit card. Google's console may show these menus in your language.

1. Open https://console.cloud.google.com/projectcreate, name the project `playbooks-kobo` and click **Create**.
2. Open https://console.cloud.google.com/apis/library/books.googleapis.com, check that `playbooks-kobo` is the project selected at the top of the page, and click **Enable**.
3. Open https://console.cloud.google.com/auth/overview and click **Get started**:
   - App name: `playbooks-kobo`. User support email: your email.
   - Audience: **External**.
   - Contact information: your email. Accept the policy and click **Create**.
4. Open **Audience** (https://console.cloud.google.com/auth/audience). Under **Test users**, click **Add users**, type the email of the Google account that has your books, and click **Save**.
5. Open **Clients** (https://console.cloud.google.com/auth/clients) and click **Create client**. Choose the application type **Desktop app**, name it `playbooks-kobo`, click **Create**, and then click **Download JSON**.
6. Save the downloaded file as `client_secret.json` in the program's data folder:
   - Windows: `C:\Users\<your user>\.playbooks-kobo\client_secret.json`
   - macOS and Linux: `~/.playbooks-kobo/client_secret.json` (`~` is your home folder)

   If the folder does not exist, create it in the terminal: `mkdir %USERPROFILE%\.playbooks-kobo` on Windows, `mkdir ~/.playbooks-kobo` on macOS and Linux, where a folder whose name starts with a dot is hidden.

Keep this file private, and also `token.json`, which the program saves in the same folder in step 3 and which gives access to your Play Books library. Do not share them and do not commit them to a repository.

**Why you renew the access every 7 days.** The app stays in Google's "Testing" mode, with you as its only test user. In that mode, Google ends the authorization 7 days after you give it. You do nothing every week: the next time you send books after those 7 days, the program asks you to renew, and you click **Continue** twice in the browser. Publishing the app ("Publish app" on the Audience page) would remove this, but in December 2026 the console kept that button disabled for the project these steps were written with, so they do not rely on it.

### 3. Authorize the program

In the terminal (step 1), run:

```
python playbooks_kobo.py authorize
```

The browser opens a Google page. Choose your account. Google warns that it has not verified the app: click **Continue**, because the app is your own. On the next page, click **Continue** again to allow access to your books. When the page says "Done.", close it and check that the terminal says "Authorization saved."

### 4. Language and country (optional)

The program follows your computer's language (English or Portuguese) and region. Google's Books API needs a country. If your computer's region is not the country of your Google account, or if the program reports error 403, create a file called `config.json` in the data folder:

```json
{"language": "en", "country": "PT"}
```

`country` is the two-letter code of your Google account's country, and `language` is `en` or `pt`.

### 5. See the plan (it copies nothing)

Plug in the Kobo. If the Kobo asks, tap **Connect**. Then run:

```
python playbooks_kobo.py plan
```

It shows how many of your Play Books books are already on the Kobo, how many are missing and how many are duplicates. The full list, book by book, is saved as `plan.csv` in the data folder. It opens in Excel, and its last column is each book's Google id.

### 6. First sync

Choose how to start:

- `python playbooks_kobo.py sync --start new` sends nothing now. From then on, it sends only the books you add to Play Books.
- `python playbooks_kobo.py sync --start all` also sends the books that are in Play Books and missing on the Kobo. The Kobo must be plugged in, so the program can see which books are already there.

You make this choice once: later syncs take no `--start`. When it finishes, eject the Kobo so it imports the new books.

## Everyday use

1. Add books to Play Books as usual.
2. Plug in the Kobo.
3. Open the window with `python app_kobo.py` and click **Send to the Kobo** (**Look for new books** when no book is waiting). Either way the program first asks Play Books for new books; then a bar shows each book as it is downloaded and copied.
4. When it finishes, eject the Kobo.

If you click the button while the Kobo is not plugged in, the new books are downloaded anyway and wait; they are copied the next time you click the button with the Kobo plugged in. On the command line, `python playbooks_kobo.py sync` does the same as the button, and `python playbooks_kobo.py status` shows what has been done and which books failed.

### The window

The window opens in Microsoft Edge or Google Chrome as an app, without browser bars; if neither is installed, it opens in your default browser. It runs only on your computer (on `127.0.0.1`) and closes its local server shortly after you close the window.

- **Library**: every book in your Play Books as of the last sync, with its cover and its state: on the Kobo, to send, only in Play Books, not to send, duplicate, failed or DRM. Search by title or author.
- **Categories**: your own groups of books, in the left column. Each category has a **Kobo** switch: switched off, none of its books goes to the Kobo, including books you add to it later. Google does not let programs read your Play Books shelves, so the categories are kept by this program.
- **Selecting books**: point at a cover and tick its box; Shift-click selects a range. The bar at the bottom adds the selected books to a category (or a new one), removes them from the open category, or marks them to send or not to send.
- **One book**: point at a book to see what its state allows: send it, send it again (it is already on the Kobo), or mark it not to send. A book in a switched-off category cannot be marked to send.
- **Language**: EN or PT at the top right.

Marking a book to send puts it in the queue; it is copied the next time you click **Send to the Kobo**.

To put the window on the Windows desktop, open PowerShell in the program's folder and run:

```powershell
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Play Books to Kobo.lnk"); $s.TargetPath = (Get-Command pythonw).Source; $s.Arguments = "`"$PWD\app_kobo.py`""; $s.WorkingDirectory = "$PWD"; $s.IconLocation = "$PWD\kobo.ico"; $s.Save()
```

## Books you do not want on the Kobo

In the window, put them in a category and switch its **Kobo** switch off, or mark them one by one as not to send. If Play Books has two copies of a book, the program sends only one and marks the other as a duplicate: hold back the copy that is not marked duplicate.

Without the window, the file `exclude.txt` in the data folder does the same: one Google id per line, and anything after `#` is a note for you. You can copy each book's id from the last column of `plan.csv`.

A book that is already on the Kobo stays there: the program never deletes anything from the Kobo.

## How it knows a book is already on the Kobo

It compares titles and authors with the Kobo's library, read from a copy of the Kobo's database (the original is never written). Accents, punctuation, letter case and file extensions are ignored, and when both sides list authors, they must share at least one name. A title that contains the other one counts as the same book only when both list authors and, in addition, the shorter title has three or more words or the rest names a series with a number, as in "Longmire 01 - The Cold Dish" and "The Cold Dish". A title that differs only by a number, as in "Wolf Hall 2" and "Wolf Hall", counts as a different book, because it is usually a sequel. The `plan` command shows the first 15 partial matches, and `plan.csv` marks all of them as `partial` in its match column, so you can check them.

## The data folder

| File | What it is |
|---|---|
| `client_secret.json` | Your Google credential (step 2). Keep it private. |
| `token.json` | Your authorization (step 3). Keep it private: it gives access to your Play Books library. |
| `config.json` | Language and country (step 4); the window's EN/PT switch saves the language here. |
| `state.json` | The books already handled and what happened to each. |
| `categories.json` | Your categories, their books and their Kobo switch. |
| `exclude.txt` | Books marked one by one as not to send. |
| `covers/` | Book covers, downloaded once for the window. |
| `outbox/` | Downloaded books waiting for the Kobo. |
| `plan.csv` | The last plan, book by book. |
| `log.txt` | What the program did, run by run. |

## When something goes wrong

- **"Access blocked" or "has not completed the Google verification process"** when you authorize: your Google account is not a test user. Go back to step 2.4.
- **"Google's authorization expired or was revoked"**: run `python playbooks_kobo.py authorize` again, or click **Renew** when the window asks you.
- **Error 403**: first check the country in `config.json` (step 4).
- **The Kobo is not found**: check that it appears as a drive on the computer. When you plug it in, the Kobo asks whether to connect; tap **Connect**.
- **Not enough space on the Kobo**: the program says how much it needs. Free some space on the Kobo, or mark books not to send, and click the button again.
- **A book failed**: `python playbooks_kobo.py status` lists the failures. Each failed download is tried again at the next syncs, up to three attempts in all; a book that Google offers no file for is not tried again.
- **"categories.json cannot be read"**: the file was damaged or edited by hand, and the program sends nothing until it can read it again. Fix the file. If you delete it instead, your categories are gone and the books they held back can be sent: before the next sync, make the categories again and switch them off.

## Removing the access

Open https://myaccount.google.com/connections, choose `playbooks-kobo` and remove its access. To remove everything the program keeps on your computer, delete the data folder.

## Tests

```
python test_playbooks_kobo.py
```

## License

MIT. See [LICENSE](LICENSE).
