"""Shared paths and credentials for the medallion notebooks.

Locally, every Lakehouse is a folder under ./data/lakehouse.
In a Fabric Python notebook, the same code writes to OneLake: set the
workspace and Lakehouse names below (or via environment variables).
"""

import os

try:  # Only exists inside Fabric notebooks
    import notebookutils  # type: ignore[import-not-found]

    IN_FABRIC = True
except ImportError:
    IN_FABRIC = False

# --- Fabric settings (layout C: engineering workspace + gold workspace) ---
DATA_WORKSPACE = os.getenv("FABRIC_DATA_WORKSPACE", "Sales-Data-Prod")
GOLD_WORKSPACE = os.getenv("FABRIC_GOLD_WORKSPACE", "Sales-Gold-Prod")
ONELAKE = "onelake.dfs.fabric.microsoft.com"

# --- Local settings ---
LOCAL_ROOT = os.getenv("MEDALLION_LOCAL_ROOT", "./data")


def _lakehouse_root(workspace: str, lakehouse: str) -> str:
    if IN_FABRIC:
        return f"abfss://{workspace}@{ONELAKE}/{lakehouse}.Lakehouse"
    return f"{LOCAL_ROOT}/lakehouse/{lakehouse}"


BRONZE = _lakehouse_root(DATA_WORKSPACE, "bronze") + "/Tables"
SILVER = _lakehouse_root(DATA_WORKSPACE, "silver") + "/Tables"
GOLD = _lakehouse_root(GOLD_WORKSPACE, "gold") + "/Tables"

# Raw files land in the bronze Lakehouse's Files/ area.
# In Fabric, attach bronze as the notebook's default Lakehouse so it's mounted.
LANDING = (
    "/lakehouse/default/Files/landing"
    if IN_FABRIC
    else f"{LOCAL_ROOT}/lakehouse/bronze/Files/landing"
)


def storage_options() -> dict[str, str] | None:
    """Credentials for delta-rs / Polars. None locally."""
    if not IN_FABRIC:
        return None
    token = notebookutils.credentials.getToken("storage")
    return {"bearer_token": token, "use_fabric_endpoint": "true"}
