"""Where the SurRoL plugin's robot classes live.

Written by ``repro.pyrualean_plugin.install``.  The installed plugin modules
put this path on ``sys.path`` so they can import ``repro.code_as_action``
regardless of the working directory the episode is launched from.
"""

REPO_ROOT = '/mnt/e/so101/project_trials/pyrua-surrol'

__all__ = ["REPO_ROOT"]
