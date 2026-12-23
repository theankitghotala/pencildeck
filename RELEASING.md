# Making a release

PencilDeck's install page and update list are a static site on the `gh-pages` branch, served by GitHub Pages at https://theankitghotala.github.io/pencildeck/. Blender reads `index.json` there to offer updates.

## One time only

On GitHub, open the repository's Settings → Pages. Under "Build and deployment", set:
- Source: **Deploy from a branch**
- Branch: **gh-pages** / **(root)**

Then press Save.

## Every release

1. **Raise the version** in all three places. Never publish two different builds under the same version: Blender won't see the second one.
   - `extension/blender_manifest.toml`: `version`
   - `float/PencilDeck Float.ahk`: the first comment line and `;@Ahk2Exe-SetVersion`
   - `CHANGELOG.md`: move "Unreleased" under the new version and date
2. **Start from the published site.** Copy the `gh-pages` branch into `dist/site`. The old versions then stay in the update list.
3. **Build** with Blender 5.2 or newer:
   ```
   python tools/build_release.py --blender "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
   ```
   On Windows with AutoHotkey v2 installed, it also builds `PencilDeck-Float-<version>.exe`. It needs AutoHotkey's compiler, Ahk2Exe, in `C:\Program Files\AutoHotkey\Compiler\` or `tools/ahk2exe/`. Get it from https://github.com/AutoHotkey/Ahk2Exe/releases.
4. **Test.** In Blender, add `dist/site/index.json` as a remote repository (as a `file:///` address) and install PencilDeck from it. Then open `dist/site/index.html` in a browser and drag the button into Blender.
5. **Publish.** Copy `dist/site` into the `gh-pages` branch, then commit and push. GitHub Pages updates the site within a few minutes.
6. **Tag** the release in git, for example `v0.1.1`.
