import os
from pathlib import Path
from azure.storage.blob import BlobServiceClient
from azure.identity import DefaultAzureCredential

# ---------------------------------------------------------
# 1. LOCAL DATASET PATH
# Change this to the folder where your MRI dataset is stored
# It must contain "yes" and "no" subfolders
# ---------------------------------------------------------
LOCAL_DATASET = Path(r"C:\Users\omelh\Documents\lab5_60107031\assignment\data\brain_tumor_dataset")

# ---------------------------------------------------------
# 2. ADLS CONTAINER NAME
# ---------------------------------------------------------
CONTAINER_NAME = "bronze"

# Prefix inside container
PREFIX = "tumor_images"  # will become: bronze/tumor_images/yes and bronze/tumor_images/no

def upload_images():
    # ---------------------------------------------------------
    # 3. AUTHENTICATION
    # ---------------------------------------------------------
    # Option 1: Set AZURE_STORAGE_CONNECTION_STRING in CMD
    conn_str = os.getenv("DefaultEndpointsProtocol=https;AccountName=60107031lab5;AccountKey=QnCkCSxoDAeaVgHyIyw8PESOoCgNtGv69hDSw5R+Pg+KS+nV2dL+TzH7QlcrgGdEuV4tX1aD/Ltx+AStkkAoFw==;EndpointSuffix=core.windows.net")

    # Option 2: Set URL + Key in CMD
    storage_account_url = os.getenv("https://60107031lab5.blob.core.windows.net")  
    storage_account_key = os.getenv("QnCkCSxoDAeaVgHyIyw8PESOoCgNtGv69hDSw5R+Pg+KS+nV2dL+TzH7QlcrgGdEuV4tX1aD/Ltx+AStkkAoFw==")

    blob_service = None

    if conn_str:
        print("📡 Using AZURE_STORAGE_CONNECTION_STRING")
        try:
            blob_service = BlobServiceClient.from_connection_string(conn_str)
        except Exception as e:
            raise RuntimeError(f"Failed with connection string: {e}")
    elif storage_account_url and storage_account_key:
        print("📡 Using account URL + key")
        try:
            blob_service = BlobServiceClient(
                account_url=storage_account_url,
                credential=storage_account_key
            )
        except Exception as e:
            raise RuntimeError(f"Failed with URL/key: {e}")
    elif storage_account_url:
        print("📡 Using DefaultAzureCredential")
        try:
            cred = DefaultAzureCredential()
            blob_service = BlobServiceClient(account_url=storage_account_url, credential=cred)
        except Exception as e:
            raise RuntimeError(f"Failed with DefaultAzureCredential: {e}")
    else:
        raise RuntimeError(
            "Missing Azure credentials. Set one of the following in CMD:\n"
            "- AZURE_STORAGE_CONNECTION_STRING\n"
            "- OR AZURE_STORAGE_ACCOUNT_URL + AZURE_STORAGE_ACCOUNT_KEY\n"
            "- OR login via Azure CLI and set URL"
        )

    # ---------------------------------------------------------
    # 4. Validate local dataset
    # ---------------------------------------------------------
    if not LOCAL_DATASET.exists() or not LOCAL_DATASET.is_dir():
        raise RuntimeError(f"Local dataset path invalid: {LOCAL_DATASET}")

    # ---------------------------------------------------------
    # 5. Get container client
    # ---------------------------------------------------------
    container = blob_service.get_container_client(CONTAINER_NAME)

    print("📁 Checking container...")
    try:
        container.create_container()
        print("🆕 Container created.")
    except Exception:
        print("✔️ Container already exists.")

    print("📤 Uploading dataset...")

    for label in ["yes", "no"]:
        local_path = LOCAL_DATASET / label
        if not local_path.exists() or not local_path.is_dir():
            print(f"⚠️ Missing folder: {local_path}")
            continue

        for img_file in local_path.iterdir():
            if not img_file.is_file():
                continue

            blob_path = f"{PREFIX}/{label}/{img_file.name}"
            blob_client = container.get_blob_client(blob_path)

            try:
                if blob_client.exists():
                    print(f"⏩ Skipped (exists): {blob_path}")
                    continue
            except:
                pass

            try:
                with open(img_file, "rb") as f:
                    blob_client.upload_blob(f)
                print(f"✅ Uploaded: {blob_path}")
            except Exception as e:
                print(f"❌ Upload failed {blob_path}: {e}")

    print("\n🎉 Ingestion complete!")

# ---------------------------------------------------------
# 6. Run the uploader
# ---------------------------------------------------------
if __name__ == "__main__":
    upload_images()
