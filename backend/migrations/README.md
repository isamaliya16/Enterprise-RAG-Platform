# Document catalog migration

Run this migration manually once. The application does not run it at startup.
It creates the catalog for new uploads and does not copy existing documents.

## Windows PowerShell

1. Open a terminal in the repository root and enter the backend directory.

   ```powershell
   Set-Location backend
   ```

2. Use the Python environment that already has the backend dependencies installed.
   If your environment is active, use `python` as shown below.
   Enter the PostgreSQL URL when prompted. It is not displayed.

   ```powershell
   $secureUrl = Read-Host "Neon DATABASE_URL" -AsSecureString
   $env:DATABASE_URL = [System.Net.NetworkCredential]::new("", $secureUrl).Password
   ```

3. Run the script.

   ```powershell
   python .\scripts\migrate_document_catalog.py
   ```

4. Check the displayed host, database and username against your intended Neon
   project. Type the requested confirmation only if they match. Press Enter
   without the confirmation to cancel. Existing conflicting objects cause the
   script to stop. The migration and verification run in one transaction.

5. Clear the temporary environment variable when finished.

   ```powershell
   Remove-Item Env:DATABASE_URL
   $secureUrl.Dispose()
   Remove-Variable secureUrl
   ```

If the connection or verification fails, check the intended database and
existing objects before retrying. If the connection drops during commit, the
outcome may be uncertain. Do not remove existing objects to force a retry.
