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
