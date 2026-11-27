$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Python não encontrado. Instale o Python 3.10+ e tente novamente."
}

py -3 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw "Não foi possível criar o ambiente virtual." }

& .\.venv\Scripts\python.exe -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Não foi possível atualizar o pip." }

& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Não foi possível instalar as dependências." }

Write-Host "Instalação concluída. Inicie a API com .\scripts\run.ps1"
