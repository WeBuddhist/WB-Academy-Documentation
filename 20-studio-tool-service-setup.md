# 20. Studio Tool Service — Local & Server Setup

The **studio tool service** is a separate container that does the heavy work for Studio tools. The first tool is **"Course from a teaching recording"**: an author uploads a recording, and the service cleans the audio, transcribes it (Tibetan, with Monlam AI), suggests a course (with an AI model through OpenRouter), and cuts the audio for each lesson.

**Repository:** [https://github.com/Webuddhist-tech/wb-academy-studio-tool-service](https://github.com/Webuddhist-tech/wb-academy-studio-tool-service)

---

## How the pieces fit together

| Piece | What it does | Where it comes from |
| --- | --- | --- |
| `studio-tool-service` container | Does the heavy work in the background | `wb-academy-studio-tool-service` repo |
| `studio_tool_service.py` Tutor plugin | Adds the container to Tutor and gives Studio its settings | The [appendix](#appendix--the-tutor-plugin-file) of this guide |
| `course_from_recording` app | Keeps track of jobs, puts them on the queue, writes the course | `sherab-custom-plugin` (Studio only) |
| Studio Extension MFE | The pages the author works in | `frontend-app-studio-extension` — see [19](19-studio-extension-setup.md) |
| Authoring MFE | The "From a teaching recording" button on an empty course outline | `frontend-app-authoring` |

```
Author (browser) ──uploads recording──▶ S3 (private bucket, studio-tools/ folder)
       │
       ▼
Studio (course_from_recording) ──puts the job on──▶ Redis queue ──▶ studio-tool-service
       ▲                                                              │
       └──────────────────── progress updates ────────────────────────┘
```

---

## Prerequisites

| Requirement | Value |
| --- | --- |
| Studio Extension MFE | Already set up — see [19. Studio Extension MFE](19-studio-extension-setup.md) |
| S3 | Already set up — see [13. S3 Plugin Setup](13-s3-plugin-setup.md) |
| Monlam AI key | For Tibetan transcription. Ask the team lead. |
| OpenRouter key | For suggesting the course. The same `OPENROUTER_API_KEY` the AI course creator uses. |
| Memory | The service needs up to **4 GB** of memory and **2 CPUs** on top of Open edX |
| Disk | About **3 GB** for the image (most of it is PyTorch) |

> 🔑 **Keys go in `config.yml` only** (with `tutor config save --set ...`). Never put them in a plugin file or in git.

> Make sure your Tutor virtual environment is activated. Every command below calls `tutor` directly.

---

## Part 1 — Local setup (`tutor dev`)

On your laptop the service runs **your local checkout's code**, so code changes only need a restart.

All commands run from your Tutor root folder:

```bash
cd "$(tutor config printroot)"
```

### 1. Get the code

```bash
git clone -b wba-ulmo1-stage https://github.com/Webuddhist-tech/wb-academy-studio-tool-service.git
```

Also make sure these are on a branch that has the recording tool (`wba-ulmo1-stage` or newer):

- `sherab-custom-plugin` (mounted — see [02](02-tutor-setup-customization-guide.md))
- `frontend-app-authoring` (mounted — see [03](03-mounting-frontend-mfe.md))
- `frontend-app-studio-extension` (branch `wba-studio-ulmo1-stage` — see [19](19-studio-extension-setup.md))

### 2. Add the Tutor plugin

Create `studio_tool_service.py` in your Tutor plugins folder (`tutor plugins printroot`) and paste in the code from the [appendix](#appendix--the-tutor-plugin-file). Then turn it on:

```bash
tutor plugins enable studio_tool_service
```

### 3. Add the button to the authoring MFE

Add these two patches to the same plugin file that registers `studio-extension` (for example `extension_mfe.py`, from [19](19-studio-extension-setup.md)):

```python
# Where the authoring MFE links to the studio-extension MFE.
# Dev serves it on its own port, production as a path on MFE_HOST.
AUTHORING_STUDIO_EXTENSION_URL = """
config.STUDIO_EXTENSION_MFE_URL = process.env.NODE_ENV === 'development'
  ? 'http://{{ MFE_HOST }}:{{ get_mfe('studio-extension')['port'] }}/studio-extension'
  : '{% if ENABLE_HTTPS %}https{% else %}http{% endif %}://{{ MFE_HOST }}/studio-extension';
"""

# "From a teaching recording" in the "Create with a tool" menu of an empty course outline.
AUTHORING_RECORDING_TOOL_SLOT = """
const { default: RecordingCourseTool } = await import('./src/plugins/RecordingCourseTool');
addPlugins(config, 'org.openedx.frontend.authoring.course_outline_create_tools.v1', [
  {
    op: PLUGIN_OPERATIONS.Insert,
    widget: {
      id: 'sherab_recording_course_tool',
      type: DIRECT_PLUGIN,
      priority: 60,
      RenderWidget: RecordingCourseTool,
    },
  },
]);
"""

hooks.Filters.ENV_PATCHES.add_items([
    ("mfe-env-config-runtime-definitions-authoring", AUTHORING_STUDIO_EXTENSION_URL),
    ("mfe-env-config-runtime-definitions-authoring", AUTHORING_RECORDING_TOOL_SLOT),
])
```

### 4. Settings and keys

Tell Tutor where your checkout is, and add the keys:

```bash
tutor config save \
  --set STUDIO_TOOL_SERVICE_SOURCE_DIR="$(tutor config printroot)/wb-academy-studio-tool-service" \
  --set STUDIO_TOOL_SERVICE_MONLAM_API_KEY=... \
  --set OPENROUTER_API_KEY=...
```

> Skip `OPENROUTER_API_KEY` if you already set it for the AI course creator.

### 5. Build, start and update the database

```bash
tutor images build studio-tool-service
tutor dev start -d
tutor dev run cms ./manage.py cms migrate
```

- The build takes a while the first time (about 3 GB).
- It may print `ERROR: failed to configure registry cache importer`. That is harmless — ignore it.
- The database update runs in **`cms`**, not `lms`: the recording tool lives in Studio only.

### 6. Verify

```bash
tutor dev logs -f studio-tool-service
```

It should say it is **waiting for jobs**.

Then in Studio:

- [ ] Open a **new, empty course** → the course outline shows **"Create with a tool"** → **"From a teaching recording"**
- [ ] It opens the Studio Extension at `http://apps.local.openedx.io:2004/studio-extension/...`
- [ ] Upload a **short** recording (a minute or two — every minute uses Monlam credits) and go through the steps

### Day to day

| You changed… | Run |
| --- | --- |
| Service code (`src/`) | `tutor dev restart studio-tool-service` |
| `requirements.txt` or `Dockerfile` | `tutor images build studio-tool-service` then `tutor dev start -d` |
| `sherab-custom-plugin` models | `tutor dev run cms ./manage.py cms migrate` |

---

## Part 2 — Server setup (staging and production)

On a server there is **no checkout**. Tutor builds the image **straight from GitHub** at a branch, the same way it builds edx-platform.

Staging and production are set up the same way. Only the branch names change:

| | Staging | Production |
| --- | --- | --- |
| Service, sherab plugin, authoring, brand | `wba-ulmo1-stage` | `wba-ulmo1-prod` |
| Studio Extension MFE | `wba-studio-ulmo1-stage` | `wba-studio-ulmo1-prod` |
| Public bucket (lesson audio) | `sherab-public-assets-dev` | `sherab-public-assets` |

### 1. Merge the code

For **production**, first merge `wba-ulmo1-stage` → `wba-ulmo1-prod` (with a PR, see [16](16-development-testing-deployment-workflow.md)) in:

- `wb-academy-studio-tool-service`
- `sherab-custom-plugin`
- `frontend-app-authoring`
- `brand-openedx` — **before** building the MFEs, or the new pages have no styles

And `wba-studio-ulmo1-stage` → `wba-studio-ulmo1-prod` in `frontend-app-studio-extension`.

### 2. Add the Tutor plugin

Create `studio_tool_service.py` in the server's plugins folder (`tutor plugins printroot`, usually `~/.local/share/tutor-plugins/`) and paste in the code from the [appendix](#appendix--the-tutor-plugin-file). Then:

```bash
tutor plugins enable studio_tool_service
```

### 3. Update the server's other plugins

| Plugin file | What to add |
| --- | --- |
| `forked-mfe.py` | The `studio-extension` MFE (see [19](19-studio-extension-setup.md), Part 2) **and** the two authoring patches from Part 1, step 3 above |
| Brand plugin | `studio-extension` in the list of MFEs, next to `extension` |
| Header / footer plugin | `studio-extension` in the list of MFEs, next to `extension` (see [14](14-header-footer-brand-override.md)) |
| `configuration_plugin.yml` | If it still has old `GEMINI_...` settings for the AI course creator, replace them with `OPENROUTER_API_KEY` / `OPENROUTER_MODEL` |

### 4. Settings and keys

Use the branch and bucket for **that** server (staging shown — see the table above for production):

```bash
tutor config save \
  --set STUDIO_TOOL_SERVICE_REPOSITORY_VERSION=wba-ulmo1-stage \
  --set STUDIO_TOOL_SERVICE_MONLAM_API_KEY=... \
  --set OPENROUTER_API_KEY=... \
  --set STUDIO_TOOL_SERVICE_PUBLIC_BUCKET=sherab-public-assets-dev \
  --set STUDIO_TOOL_SERVICE_PUBLIC_DOMAIN=sherab-public-assets-dev.s3.ap-south-1.amazonaws.com
```

> ⚠️ **Always set the public bucket yourself.** If you leave it out, it can end up pointing at the **private** bucket, and learners can't play the lesson audio.

> ❌ **Don't** set `STUDIO_TOOL_SERVICE_SOURCE_DIR` on a server — it is only for laptops, and when it is set it wins over GitHub.

> Optional, recommended for production: a separate AWS key that can only reach the `studio-tools/` folder:
> `--set STUDIO_TOOL_SERVICE_AWS_ACCESS_KEY_ID=... --set STUDIO_TOOL_SERVICE_AWS_SECRET_ACCESS_KEY=...`
> Without it, the service uses the Open edX AWS key.

### 5. Allow uploads in S3

The author's browser uploads the recording **straight to S3**, so the **private** bucket needs a CORS rule.

In the AWS console: **S3 → the private bucket → Permissions → Cross-origin resource sharing (CORS)**, and add:

```json
[
  {
    "AllowedOrigins": ["https://<apps host>"],
    "AllowedMethods": ["GET", "PUT"],
    "AllowedHeaders": ["*"],
    "ExposeHeaders": ["ETag"],
    "MaxAgeSeconds": 3000
  }
]
```

- `<apps host>` is the MFE address: `tutor config printvalue MFE_HOST`
- If the bucket already has CORS rules, **add** this one — don't replace the others.
- For local testing against the same bucket, also add `http://apps.local.openedx.io:2004`.

Also check that **Studio's AWS key can write to the public bucket** (Studio copies the finished lesson audio there).

### 6. Check the settings

```bash
tutor plugins list | grep studio_tool_service
tutor config printvalue STUDIO_TOOL_SERVICE_REPOSITORY_VERSION
tutor config printvalue STUDIO_TOOL_SERVICE_BUCKET
tutor config printvalue STUDIO_TOOL_SERVICE_PUBLIC_BUCKET
tutor config printvalue STUDIO_TOOL_SERVICE_PUBLIC_DOMAIN
tutor config printvalue STUDIO_TOOL_SERVICE_SOURCE_DIR
```

Check the keys are set **without printing them**:

```bash
for k in STUDIO_TOOL_SERVICE_MONLAM_API_KEY STUDIO_TOOL_SERVICE_OPENROUTER_API_KEY STUDIO_TOOL_SERVICE_TOKEN; do
  v=$(tutor config printvalue $k); echo "$k: $([ -n "$v" ] && echo set || echo MISSING)"
done
```

| Line | Expected |
| --- | --- |
| `studio_tool_service` | `✅ enabled` |
| `REPOSITORY_VERSION` | `wba-ulmo1-stage` (staging) / `wba-ulmo1-prod` (production) |
| `BUCKET` | the **private** Open edX bucket |
| `PUBLIC_BUCKET` | `sherab-public-assets-dev` (staging) / `sherab-public-assets` (production) |
| `PUBLIC_DOMAIN` | the public bucket's address |
| `SOURCE_DIR` | **empty** |
| The three keys | all `set` |

### 7. Build

```bash
tutor images build openedx
tutor images build studio-tool-service
tutor images build mfe
```

| Image | Why |
| --- | --- |
| `openedx` | picks up the new `sherab-custom-plugin` code |
| `studio-tool-service` | the service itself — Docker downloads the branch from GitHub |
| `mfe` | the authoring button and the Studio Extension pages |

### 8. Start and update the database

```bash
tutor local start -d
tutor local run cms ./manage.py cms migrate
tutor local logs -f studio-tool-service
```

The logs should say it is **waiting for jobs**.

> If you use `tutor local launch` instead of `start`, it runs the database update for you.

### 9. Test

- [ ] In Studio, create a **new, empty course** → **"Create with a tool"** → **"From a teaching recording"**
- [ ] Upload a **short** recording and go through every step until the course is written
- [ ] Open the course in the LMS and play a lesson's audio

---

## Releasing a change later

1. Merge the change into the server's branch (with a PR).
2. In Studio, check that **no recording is being processed**. A job that is cut off is picked up again when the service starts, but the step it was on starts over.
3. On the server:

```bash
tutor images build studio-tool-service
tutor local start -d
```

The build downloads the branch again, so it always gets the latest commit.

If the change touched `sherab-custom-plugin` or an MFE, also rebuild `openedx` / `mfe` and run the `cms migrate` command.

---

## Troubleshooting

| Problem | Cause | Fix |
| --- | --- | --- |
| `pull access denied for studio-tool-service` on `tutor local start` | The image was never built on this server | `tutor images build studio-tool-service`, then start again |
| `No installed app with label 'course_from_recording'` | The command ran in `lms` | Run it in `cms`: `tutor local run cms ./manage.py cms migrate`. If `cms` says the same, rebuild the `openedx` image. |
| Upload stops at 0% / CORS error in the browser console | The private bucket has no CORS rule for the apps host | Step 5 |
| Lesson audio doesn't play in the LMS | `PUBLIC_BUCKET` points at the private bucket | Set `STUDIO_TOOL_SERVICE_PUBLIC_BUCKET` and `..._PUBLIC_DOMAIN` (step 4), then `tutor config save` and restart |
| The job stays on "waiting" forever | The service isn't running, or can't reach Redis | `tutor local logs -f studio-tool-service` |
| No "From a teaching recording" button | The authoring patches are missing, or the course isn't empty | Step 3, rebuild `mfe`. The button only shows on an **empty** course outline. |
| Pages look unstyled | `brand-openedx` wasn't merged before the MFE build | Merge it, then `tutor images build mfe` |
| Build: `ERROR: failed to configure registry cache importer` | Harmless — no image cache exists | Ignore it |

---

## All settings

| Setting | Default |
| --- | --- |
| `STUDIO_TOOL_SERVICE_SOURCE_DIR` | empty — on a laptop, your checkout |
| `STUDIO_TOOL_SERVICE_REPOSITORY` | the service repo on GitHub |
| `STUDIO_TOOL_SERVICE_REPOSITORY_VERSION` | `main` — set `wba-ulmo1-stage` / `wba-ulmo1-prod` on servers |
| `STUDIO_TOOL_SERVICE_BUCKET` | the private Open edX bucket (`S3_STORAGE_BUCKET`) |
| `STUDIO_TOOL_SERVICE_PREFIX` | `studio-tools` — the folder in that bucket |
| `STUDIO_TOOL_SERVICE_PUBLIC_BUCKET` / `..._PUBLIC_DOMAIN` | the partner-logo bucket — **set them yourself** |
| `STUDIO_TOOL_SERVICE_AWS_ACCESS_KEY_ID` / `..._SECRET_ACCESS_KEY` | the Open edX AWS key |
| `STUDIO_TOOL_SERVICE_MONLAM_API_KEY` | empty — **required** |
| `STUDIO_TOOL_SERVICE_OPENROUTER_API_KEY` | `OPENROUTER_API_KEY` — **required** |
| `STUDIO_TOOL_SERVICE_OPENROUTER_MODEL` | `OPENROUTER_MODEL`, or `google/gemini-2.5-flash-lite` |
| `STUDIO_TOOL_SERVICE_MAX_RECORDING_MINUTES` | `240` |
| `STUDIO_TOOL_SERVICE_MEMORY_LIMIT` / `..._CPUS` | `4g` / `2` |
| `STUDIO_TOOL_SERVICE_REDIS_DB` | `3` (Open edX uses 0 and 1) |
| `STUDIO_TOOL_SERVICE_TOKEN` | made automatically — the secret the service and Studio share |

More detail: [`docs/tutor-setup.md`](https://github.com/Webuddhist-tech/wb-academy-studio-tool-service/blob/main/docs/tutor-setup.md) in the service repo.

---

## Key files

| File | Path |
| --- | --- |
| Tutor plugin | `studio_tool_service.py` in `tutor plugins printroot` (code in the [appendix](#appendix--the-tutor-plugin-file)) |
| Local checkout | `$(tutor config printroot)/wb-academy-studio-tool-service` |
| Local authoring patches | `extension_mfe.py` (in `tutor plugins printroot`) |
| Server MFE registry + authoring patches | `~/.local/share/tutor-plugins/forked-mfe.py` |
| Studio side | `sherab-custom-plugin/course_from_recording/` |

**Related:** [13 — S3 Plugin Setup](13-s3-plugin-setup.md) · [16 — Deployment Workflow](16-development-testing-deployment-workflow.md) · [19 — Studio Extension MFE](19-studio-extension-setup.md)

---

## Appendix — the Tutor plugin file

Save this as `studio_tool_service.py` in `tutor plugins printroot`. It has **no keys** in it — keys go in `config.yml`.

> If you change the plugin on a server, update this copy too, so the next setup gets the same file.

```python
"""
Tutor plugin for the studio tool service: the container that runs the heavy background jobs of
WeBuddhist Studio tools (the first one is "course from a recording").

It adds the container to `tutor local` / `tutor dev`, lets `tutor images build studio-tool-service`
build the image (from a checkout of the wb-academy-studio-tool-service repo on this machine, or else
straight from GitHub at a branch), and gives Studio (the sherab plugin) the queue, bucket and
shared-secret settings. Setup steps and the list of settings:
that repo's docs/tutor-setup.md.
"""
import os

from tutor import hooks

VERSION = "0.0.1"

hooks.Filters.CONFIG_DEFAULTS.add_items([
    ("STUDIO_TOOL_SERVICE_VERSION", VERSION),
    ("STUDIO_TOOL_SERVICE_DOCKER_IMAGE", "studio-tool-service:{{ STUDIO_TOOL_SERVICE_VERSION }}"),
    # Where the image is built from. On a laptop: the absolute path of a checkout (its code is also
    # mounted in `tutor dev`). On a server, leave it empty and the image is built from the repository
    # at this branch or tag, like edx-platform's EDX_PLATFORM_REPOSITORY / EDX_PLATFORM_VERSION.
    ("STUDIO_TOOL_SERVICE_SOURCE_DIR", ""),
    ("STUDIO_TOOL_SERVICE_REPOSITORY", "https://github.com/Webuddhist-tech/wb-academy-studio-tool-service.git"),
    ("STUDIO_TOOL_SERVICE_REPOSITORY_VERSION", "main"),
    # Files go in a folder of the private Open edX bucket.
    ("STUDIO_TOOL_SERVICE_BUCKET", "{{ S3_STORAGE_BUCKET|default('') }}"),
    ("STUDIO_TOOL_SERVICE_PREFIX", "studio-tools"),
    # The finished course's lesson audio goes to the public assets bucket, the same as partner logos
    # (sherab-public-assets-dev locally and on staging, sherab-public-assets in production). Only Studio
    # writes there, with the Open edX key; the domain is where the course's players load the files from.
    ("STUDIO_TOOL_SERVICE_PUBLIC_BUCKET", "{{ S3_PARTNER_LOGO_BUCKET|default('') }}"),
    ("STUDIO_TOOL_SERVICE_PUBLIC_DOMAIN", "{{ S3_PARTNER_LOGO_CUSTOM_DOMAIN|default('') }}"),
    ("STUDIO_TOOL_SERVICE_AWS_REGION", "{{ S3_REGION|default('') }}"),
    # Defaults to the Open edX key. In production, set a key that only reaches the studio-tools folder.
    ("STUDIO_TOOL_SERVICE_AWS_ACCESS_KEY_ID", "{{ OPENEDX_AWS_ACCESS_KEY }}"),
    ("STUDIO_TOOL_SERVICE_AWS_SECRET_ACCESS_KEY", "{{ OPENEDX_AWS_SECRET_ACCESS_KEY }}"),
    # Transcription: Tibetan with Monlam AI.
    ("STUDIO_TOOL_SERVICE_MONLAM_API_KEY", ""),
    # Writing the course: an AI model through OpenRouter. Defaults to the OpenRouter key and model the AI
    # course creator uses; the model is an OpenRouter model id.
    ("STUDIO_TOOL_SERVICE_OPENROUTER_API_KEY", "{{ OPENROUTER_API_KEY|default('') }}"),
    ("STUDIO_TOOL_SERVICE_OPENROUTER_MODEL", "{{ OPENROUTER_MODEL|default('google/gemini-2.5-flash-lite') }}"),
    # Tutor's Redis; Open edX uses databases 0 (Celery) and 1 (cache).
    ("STUDIO_TOOL_SERVICE_REDIS_DB", 3),
    (
        "STUDIO_TOOL_SERVICE_REDIS_URL",
        "redis://{% if REDIS_USERNAME and REDIS_PASSWORD %}{{ REDIS_USERNAME }}:{{ REDIS_PASSWORD }}@{% endif %}"
        "{{ REDIS_HOST }}:{{ REDIS_PORT }}/{{ STUDIO_TOOL_SERVICE_REDIS_DB }}",
    ),
    ("STUDIO_TOOL_SERVICE_QUEUE", "studio_tool_service:jobs"),
    ("STUDIO_TOOL_SERVICE_CMS_URL", "http://cms:8000"),
    ("STUDIO_TOOL_SERVICE_MAX_RECORDING_MINUTES", 240),
    # The server is shared with Open edX: keep the service inside these limits.
    ("STUDIO_TOOL_SERVICE_MEMORY_LIMIT", "4g"),
    ("STUDIO_TOOL_SERVICE_CPUS", 2),
])

# Generated once by `tutor config save` and kept in config.yml.
hooks.Filters.CONFIG_UNIQUE.add_items([
    ("STUDIO_TOOL_SERVICE_TOKEN", "{{ 32|random_string }}"),
])

hooks.Filters.ENV_PATCHES.add_items([
    (
        "local-docker-compose-services",
        """
studio-tool-service:
  image: {{ STUDIO_TOOL_SERVICE_DOCKER_IMAGE }}
  environment:
    REDIS_URL: "{{ STUDIO_TOOL_SERVICE_REDIS_URL }}"
    QUEUE_NAME: "{{ STUDIO_TOOL_SERVICE_QUEUE }}"
    S3_BUCKET: "{{ STUDIO_TOOL_SERVICE_BUCKET }}"
    AWS_DEFAULT_REGION: "{{ STUDIO_TOOL_SERVICE_AWS_REGION }}"
    AWS_ACCESS_KEY_ID: "{{ STUDIO_TOOL_SERVICE_AWS_ACCESS_KEY_ID }}"
    AWS_SECRET_ACCESS_KEY: "{{ STUDIO_TOOL_SERVICE_AWS_SECRET_ACCESS_KEY }}"
    MONLAM_API_KEY: "{{ STUDIO_TOOL_SERVICE_MONLAM_API_KEY }}"
    OPENROUTER_API_KEY: "{{ STUDIO_TOOL_SERVICE_OPENROUTER_API_KEY }}"
    OPENROUTER_MODEL: "{{ STUDIO_TOOL_SERVICE_OPENROUTER_MODEL }}"
    CMS_URL: "{{ STUDIO_TOOL_SERVICE_CMS_URL }}"
    SERVICE_TOKEN: "{{ STUDIO_TOOL_SERVICE_TOKEN }}"
    MAX_RECORDING_MINUTES: "{{ STUDIO_TOOL_SERVICE_MAX_RECORDING_MINUTES }}"
    CPU_THREADS: "{{ STUDIO_TOOL_SERVICE_CPUS }}"
  mem_limit: {{ STUDIO_TOOL_SERVICE_MEMORY_LIMIT }}
  cpus: {{ STUDIO_TOOL_SERVICE_CPUS }}
  restart: unless-stopped
  {% if RUN_REDIS %}depends_on:
    - redis{% endif %}
""",
    ),
    (
        # In `tutor dev`, run the code from the checkout, so edits only need a container restart.
        "local-docker-compose-dev-services",
        """
{% if STUDIO_TOOL_SERVICE_SOURCE_DIR %}
studio-tool-service:
  volumes:
    - "{{ STUDIO_TOOL_SERVICE_SOURCE_DIR }}/src:/app/src:ro"
{% endif %}
""",
    ),
    (
        # Read by the sherab plugin's course_from_recording app.
        "openedx-cms-common-settings",
        """
STUDIO_TOOL_SERVICE = {
    "REDIS_URL": "{{ STUDIO_TOOL_SERVICE_REDIS_URL }}",
    "QUEUE": "{{ STUDIO_TOOL_SERVICE_QUEUE }}",
    "BUCKET": "{{ STUDIO_TOOL_SERVICE_BUCKET }}",
    "PREFIX": "{{ STUDIO_TOOL_SERVICE_PREFIX }}",
    "PUBLIC_BUCKET": "{{ STUDIO_TOOL_SERVICE_PUBLIC_BUCKET }}",
    "PUBLIC_URL": "{% if STUDIO_TOOL_SERVICE_PUBLIC_DOMAIN %}https://{{ STUDIO_TOOL_SERVICE_PUBLIC_DOMAIN }}{% endif %}",
    "TOKEN": "{{ STUDIO_TOOL_SERVICE_TOKEN }}",
    "MAX_RECORDING_MINUTES": {{ STUDIO_TOOL_SERVICE_MAX_RECORDING_MINUTES }},
}
""",
    ),
])


# Tutor builds every image from a folder inside its env folder, so a build from the repository is listed
# with this placeholder folder, and _build_from_repository swaps it for the repository's URL.
FROM_REPOSITORY = os.path.join("plugins", "studio-tool-service", "from-repository")
_repository_url = {"value": ""}


@hooks.Filters.IMAGES_BUILD.add()
def _build_image(images, config):
    source_dir = config["STUDIO_TOOL_SERVICE_SOURCE_DIR"]
    if source_dir:
        # Tutor joins this onto its env folder; an absolute path stays as it is.
        images.append(("studio-tool-service", source_dir, "{{ STUDIO_TOOL_SERVICE_DOCKER_IMAGE }}", ()))
    elif config["STUDIO_TOOL_SERVICE_REPOSITORY"]:
        _repository_url["value"] = (
            f'{config["STUDIO_TOOL_SERVICE_REPOSITORY"]}#{config["STUDIO_TOOL_SERVICE_REPOSITORY_VERSION"]}'
        )
        images.append(("studio-tool-service", FROM_REPOSITORY, "{{ STUDIO_TOOL_SERVICE_DOCKER_IMAGE }}", ()))
    return images


@hooks.Filters.DOCKER_BUILD_COMMAND.add()
def _build_from_repository(command):
    # Docker fetches a git URL itself (https://...git#branch), so nothing needs cloning first. It
    # fetches again on every build, so a rebuild picks up new commits on the branch.
    if command and command[-1].endswith(FROM_REPOSITORY) and _repository_url["value"]:
        command = [*command[:-1], _repository_url["value"]]
    return command
```
