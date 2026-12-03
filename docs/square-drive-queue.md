# Private Drive queue for Binance Square

ChatGPT remains the writer. Drive transports drafts; it does not call an AI model.
The legacy input is unchanged unless the repository enables this feature.

## One-time setup

1. Enable the Google Drive API on a Google Cloud project on the free Standard
   tier. Create a dedicated service account and share only the private queue
   folder with that account as Viewer. Do not make the folder public.
2. Configure [Workload Identity Federation](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
   for GitHub Actions so no service-account key is stored. Map the GitHub
   repository and repository owner numeric IDs and restrict the provider and
   principal to this repository and its main branch. Grant the matching principal
   Workload Identity User on the dedicated service account, not on the project.
   The Actions workflow requests only a read-only Drive access token.
3. Set repository Actions variables: `SQUARE_DRIVE_FOLDER_ID`,
   `SQUARE_DRIVE_WIF_PROVIDER` (full provider resource name using the project
   number), `SQUARE_DRIVE_SERVICE_ACCOUNT` (email), `SQUARE_DRIVE_MODE=shadow`.
   Confirm shadow runs log a retrieved draft **and** a validated preview with a
   cover. A green run alone is not proof; a shadow failure must not block the
   current publisher. Shadow previews stay in the runner, not in public
   workflow artifacts or the Git repository.
4. Only after a successful shadow test, set `SQUARE_DRIVE_MODE=live`. The bridge
   reads the Drive input instead of the Git draft, excluding duplicate stories
   using existing receipts. Roll back by clearing the mode variable and using
   the previous producer prompt. Confirm a real cutover with a Binance post ID.

## Draft contract

- One UTF-8 schema 2 JSON object (same contract as `bridge/draft.json`) in a file
  named `square-ready-YYYYMMDDTHHMMSSZ-<16 hex story ID>.json`, or in a native
  Google Doc without the extension. Write under a `preview-` title, reread to
  verify the payload, then rename to the final name. Never modify a final file.
- The package references a fresh, exact Git market snapshot and story ID. Use
  the existing `cover_symbol` for the bundled cover, or the supported
  `image_base64` field for a real JPEG. Never insert links as image data.
- Any test file must include `"preview_only":true`. For a full shadow test that
  renders the cover, use an otherwise valid package referencing a current
  snapshot. A transport-only probe is not a full shadow test.
- The publisher still verifies freshness, deduplicates drafts and records a
  receipt only after Binance returns its post ID. The Drive draft is never
  committed to the public repository. Existing status-only receipts still live
  in Git. Neither the cron cadence nor the market data source changes.
