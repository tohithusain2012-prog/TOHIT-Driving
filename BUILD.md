# Building the TOHIT Driving APK

The APK is built in the cloud by GitHub Actions (`.github/workflows/build-apk.yml`) with
[GameCI](https://game.ci) and the Unity 6 editor image. This works from any device: you only
need to push to GitHub.

## One-time setup

### 1. Unity license (required)

The Unity editor is free for Personal use but needs a license in CI. In the GitHub repository go
to **Settings → Secrets and variables → Actions** and add:

| Secret           | Value                                                                 |
| ---------------- | --------------------------------------------------------------------- |
| `UNITY_LICENSE`  | The contents of your Unity license file (`.ulf`)                       |
| `UNITY_EMAIL`    | Your Unity account email                                               |
| `UNITY_PASSWORD` | Your Unity account password (letters and digits only, no special chars) |

How to get the `.ulf` for a Personal license:

1. On a PC with Unity installed, run (in the Unity install directory):
   `Unity -batchmode -createManualActivationFile -logFile`
   This creates a `Unity_v6000.0.75f1.alf` file.
2. Open <https://license.unity3d.com/manual>, upload the `.alf`, choose **Personal**,
   and download the `.ulf` file.
3. Paste the `.ulf` file contents into the `UNITY_LICENSE` secret.

For Unity Pro, also add a `UNITY_SERIAL` secret and skip the `.alf`/`.ulf` step.

### 2. Optional: release signing (only for the Play Store)

Without these secrets the APK is signed with Unity's debug key, which installs fine by
sideloading. To publish on Google Play you need your own keystore:

```bash
keytool -genkeypair -v -keystore tohit.keystore -alias tohit \
  -keyalg RSA -keysize 2048 -validity 10000
base64 -w 0 tohit.keystore   # macOS: base64 -i tohit.keystore
```

Add these secrets:

| Secret                     | Value                                  |
| -------------------------- | -------------------------------------- |
| `ANDROID_KEYSTORE_NAME`    | `tohit.keystore`                       |
| `ANDROID_KEYSTORE_BASE64`  | the base64 output above                |
| `ANDROID_KEYSTORE_PASS`    | keystore password                      |
| `ANDROID_KEYALIAS_NAME`    | `tohit`                                |
| `ANDROID_KEYALIAS_PASS`    | key alias password                     |

Keep the keystore file safe: Play Store updates must be signed with the same key.

## Building

- Push to `main`/`master`: the workflow runs automatically.
- Or open **Actions → Build APK → Run workflow**.
- Download the APK from the run's **Artifacts** section (`TOHIT-Driving-APK`), then install it on
  the phone (allow "install unknown apps" for your file manager/browser).
- Push a tag like `v1.0.0` to also attach the APK to a GitHub Release.

Building takes 20–60 minutes the first time (import + IL2CPP). Later runs are faster thanks to
the cached `Library` folder.

## Troubleshooting

- **"No Unity license found"**: check `UNITY_LICENSE`, `UNITY_EMAIL` and `UNITY_PASSWORD`.
- **"The unity version ... is not available"**: the exact editor image for this patch may not be
  published. Open the project in another Unity 6.0 LTS patch and update
  `ProjectSettings/ProjectVersion.txt`, then push.
- **Out of disk space**: the workflow already frees disk space; a very large `Library` cache can
  still fill the runner. Delete old caches under **Actions → Caches**.
- **Timeout**: IL2CPP Android builds are slow; the job limit is 120 minutes.
