# 19. Studio Extension MFE — Local & Staging Setup

The Studio Extension is a new MFE that extends Studio. In Tutor it is registered as **`studio-extension`**.

**Repository:** [https://github.com/Webuddhist-tech/frontend-app-studio-extension](https://github.com/Webuddhist-tech/frontend-app-studio-extension) (branch `wba-studio-ulmo1-stage`)

| Environment | URL |
| --- | --- |
| Local | `http://apps.local.openedx.io:2004/studio-extension/` |
| Staging | `https://<apps host>/studio-extension/` |

---

## Prerequisites

| Requirement | Value |
| --- | --- |
| Node.js | **24** |
| Tutor | Ulmo (same version as the other MFEs) |
| `/etc/hosts` (local only) | `local.openedx.io`, `apps.local.openedx.io`, `studio.local.openedx.io` → `127.0.0.1` |
| Existing `frontend-app-extension` clone | Needed locally — its `module.config.js` is copied in step 1 |

> **Before you start:** the changes below must be committed and pushed first.
>
> | Repository | What must be pushed |
> | --- | --- |
> | `frontend-app-studio-extension` | `.env.development`, `src/index.tsx`, `src/index.scss` |
> | `brand-openedx` | Branch `feat/studio-extension-brand` — merge it into `wba-rebranding-main` |

> Make sure your Tutor virtual environment is activated. Every command below calls `tutor` directly, so it must be on your PATH.

---

## Part 1 — Local setup (`tutor dev`)

All commands run from your Tutor root folder:

```bash
cd "$(tutor config printroot)"
```

### 1. Get the code

The folder name **must** be `frontend-app-studio-extension`, or Tutor won't find it.

```bash
git clone -b wba-studio-ulmo1-stage https://github.com/Webuddhist-tech/frontend-app-studio-extension.git
cd frontend-app-studio-extension
git clone -b wba-rebranding-v8-main https://github.com/Webuddhist-tech/frontend-component-header.git
git clone -b wba-rebranding-main https://github.com/Webuddhist-tech/frontend-component-footer.git
cp ../frontend-app-extension/module.config.js .
cd ..
```

> `module.config.js` tells the app to use your local brand, header and footer. It is **not** committed to git.

### 2. Tell Tutor about it

Add the following to your Tutor plugin file (for example `extension_mfe.py` in `tutor plugins printroot`):

```python
from tutor import hooks
from tutormfe.hooks import MFE_APPS


@MFE_APPS.add()
def _add_extension_mfe(mfes):
    mfes["studio-extension"] = {
        "repository": "https://github.com/Webuddhist-tech/frontend-app-studio-extension.git",
        "port": 2004,
        "version": "wba-studio-ulmo1-stage",
    }
    return mfes


# Let port 2004 talk to Studio (only needed locally)
hooks.Filters.ENV_PATCHES.add_item((
    "openedx-cms-development-settings",
    """
CORS_ORIGIN_WHITELIST.append("http://{{ MFE_HOST }}:{{ get_mfe('studio-extension')['port'] }}")
LOGIN_REDIRECT_WHITELIST.append("{{ MFE_HOST }}:{{ get_mfe('studio-extension')['port'] }}")
CSRF_TRUSTED_ORIGINS.append("http://{{ MFE_HOST }}:{{ get_mfe('studio-extension')['port'] }}")
""",
))
```

Enable the plugin (first time only):

```bash
tutor plugins enable extension_mfe
```

### 3. Mount the folders

Mount the app:

```bash
tutor mounts add "$(pwd)/frontend-app-studio-extension"
```

Then add `studio-extension` to the brand mount. Remove the old mount and add it again with `studio-extension` at the end of the list:

```bash
tutor mounts remove "authn,account,learner-dashboard,learning,profile,discussions,authoring,catalog,extension:$(pwd)/brand-openedx:/openedx/brand-openedx"
tutor mounts add "authn,account,learner-dashboard,learning,profile,discussions,authoring,catalog,extension,studio-extension:$(pwd)/brand-openedx:/openedx/brand-openedx"
```

Verify:

```bash
tutor mounts list
```

### 4. Install packages (Node 24)

Run `npm ci` in the app, the header and the footer:

```bash
cd frontend-app-studio-extension && npm ci
cd frontend-component-header && npm ci && cd ..
cd frontend-component-footer && npm ci && cd ../..
```

### 5. Build and start

```bash
tutor images build studio-extension-dev
tutor dev start -d studio-extension
```

> If the first start fails with an error about `webpack.dev-tutor.config.js`, run `tutor dev start -d studio-extension` again.

### 6. Verify

Open [http://apps.local.openedx.io:2004/studio-extension/](http://apps.local.openedx.io:2004/studio-extension/).

- [ ] Logged out → you are redirected to the login page
- [ ] Logged in → you see the Studio header, the page content, and the Studio footer

To follow the logs:

```bash
tutor dev logs -f studio-extension
```

---

## Part 2 — Staging setup (`tutor local`)

On the staging server the plugin file is `~/.local/share/tutor-plugins/forked-mfe.py`.

### 1. Add the MFE

Inside `_add_my_mfe` in `forked-mfe.py`, add:

```python
    mfes["studio-extension"] = {
        "repository": "https://github.com/Webuddhist-tech/frontend-app-studio-extension.git",
        "port": 2004,
        "version": "wba-studio-ulmo1-stage",
    }
```

> Staging does **not** need the "Let port 2004 talk to Studio" patch from Part 1. All MFEs share one apps host there, and Studio already allows it.

### 2. Header, footer and brand

`module.config.js` only works locally. On staging, set up the header fork, footer fork and brand **the same way staging already does it for `extension`** (see [14. Header, Footer & Brand Component Overrides](14-header-footer-brand-override.md)).

Make sure staging uses the `brand-openedx` version that includes `paragon/_studio-extension.scss`.

### 3. Build and restart

```bash
tutor config save
tutor images build mfe
tutor local start -d
```

### 4. Verify

- [ ] Open `https://<apps host>/studio-extension/` and log in
- [ ] You see the Studio header and footer

---

## Still to do

- [ ] Add a **"Course creation tools"** button on the Studio home page.
- [ ] Restrict access to **course creators** only (right now any logged-in user can open the extension).

---

## Key files

| File | Path |
| --- | --- |
| Studio Extension clone | `$(tutor config printroot)/frontend-app-studio-extension` |
| Local brand / header / footer config (gitignored) | `frontend-app-studio-extension/module.config.js` |
| Studio brand styles | `brand-openedx/paragon/_studio-extension.scss` |
| Local Tutor plugin | `extension_mfe.py` (in `tutor plugins printroot`) |
| Staging MFE registry | `~/.local/share/tutor-plugins/forked-mfe.py` |

**Related:** [03 — Mounting Frontend MFEs](03-mounting-frontend-mfe.md) · [14 — Header, Footer & Brand Overrides](14-header-footer-brand-override.md) · [16 — Deployment Workflow](16-development-testing-deployment-workflow.md)
