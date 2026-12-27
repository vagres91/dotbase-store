# DotBase Store

The list of apps you see in DotBase's **Store** section.

Open **Store** in DotBase, pick an app and press **Install**. Apps for your computer and for your Samsung TV are both here: DotBase and its sections, DB Music, DotKick and more. Each app downloads from its own latest GitHub release.

## For developers
```
registry/apps.json      the apps (id, name, category, description, icon, version, platforms)
registry/icons/*.svg    app icons
tools/add-app           adds an app and checks apps.json
tools/gen-icons.py      makes the first icons from the DotBase source
```

Add an app:

```bash
tools/add-app            # asks for name, category, repo, platform and icon
git push                 # or: tools/add-app --push
```

If the app's repo has no release yet, the Store shows it as **Coming soon**. As soon as a release has a file matching `asset_pattern` (`.deb`, `.exe` or `.wgt`), the **Install** button appears.

Check the list: `tools/add-app --validate` (file only) or `tools/add-app --validate --online` (also checks GitHub releases).

| Field | Meaning |
|---|---|
| `platforms.linux` | A `.deb`, installed with `pkexec apt-get install`. `package` is the deb name, `launch` the "Open" command. |
| `platforms.windows` | A single `.exe` that needs no installer (DotBase 4.0.5 and later). `program` is the name it is installed under. |
| `platforms.windows` with `"type": "setup"` | A program with its own setup (Tauri's `_x64-setup.exe`). The Store opens the setup and reads the installed version from Programs and Features; `program` is the name the setup uses there. Needs DotBase 4.6.1 or later. |
| `platforms.tv` | A `.wgt`, installed on the Samsung TV over Wi-Fi with `tizen install` / `sdb`. `tizen_id` is the app id in config.xml. |
| `asset_pattern` | Release file pattern; `*` is any text, `?` one character. |
| `version` | Shown when there is no release; otherwise read from the release tag (`v3.5.0`). |

Apps that share a `package` (DotBase and its sections) install and uninstall together.

**Private repos:** Store → Settings → GitHub access takes an optional token, kept only on that computer. Without one, an existing `gh auth login` is used. The token is never written to this repo.
