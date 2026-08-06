# Postman Collection

## Import

1. Postman → **Import** → select `saas-platform.postman_collection.json`
2. Click the collection name → **Variables** tab, fill in the blank ones:
   - `cognito_client_secret` — fetch it yourself, it's not committed here on purpose:
     ```bash
     aws cognito-idp describe-user-pool-client \
       --user-pool-id us-east-1_sQ9YRxway \
       --client-id 6j7jnr506qsk5vla5tburvnq3d \
       --region us-east-1 \
       --query "UserPoolClient.ClientSecret" --output text
     ```
   - `password` — the password for whichever Cognito user you're testing as
     (e.g. `admin@coffee.com`, if you followed the earlier setup)
3. **Save** the collection so the variables persist.

## Usage

1. Run **Auth → Login (Cognito)** first. Its "Tests" script pulls the ID
   token out of the response and saves it as the `id_token` variable
   automatically - every other request already has
   `Authorization: Bearer {{id_token}}` wired in.
2. Run anything under **Products**. `Create Product` also saves the new
   product's ID into `product_id`, so `Get/Update/Delete Product` work
   against it without you copy-pasting IDs around.

Tokens expire after 1 hour - if requests start failing with 401, just re-run
Login.

## Why the secrets aren't in this file

This repo is public. `cognito_client_secret` and `password` are left blank
in the collection on purpose - fill them in locally in Postman's Variables
tab (they're marked as `type: secret`, so Postman masks them in the UI and
excludes them if you ever export/share the collection with "Include
sensitive data" unchecked).
