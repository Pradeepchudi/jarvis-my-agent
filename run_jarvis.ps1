$ErrorActionPreference = 'Stop'

Write-Host 'Starting J.A.R.V.I.S. backend...' -ForegroundColor Cyan
Start-Process powershell -ArgumentList '-NoExit','-Command','python server.py' -WorkingDirectory $PSScriptRoot

Start-Sleep -Seconds 2

Write-Host 'Starting J.A.R.V.I.S. frontend...' -ForegroundColor Cyan
Start-Process powershell -ArgumentList '-NoExit','-Command','npm run dev' -WorkingDirectory $PSScriptRoot

Write-Host 'Backend: http://127.0.0.1:8765' -ForegroundColor Green
Write-Host 'Frontend: http://localhost:3000' -ForegroundColor Green
