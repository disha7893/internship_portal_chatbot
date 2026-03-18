$baseUrl = "http://127.0.0.1:5000"

Write-Host "Checking /health"
Invoke-RestMethod -Uri "$baseUrl/health" -Method GET | ConvertTo-Json -Depth 5

Write-Host "Checking /chat/help"
Invoke-RestMethod -Uri "$baseUrl/chat/help" -Method GET | ConvertTo-Json -Depth 5

Write-Host "Checking /chat/message"
$chatPayload = @{
    message = "Hi, suggest internships for python and sql"
} | ConvertTo-Json
Invoke-RestMethod -Uri "$baseUrl/chat/message" -Method POST -ContentType "application/json" -Body $chatPayload | ConvertTo-Json -Depth 5

Write-Host "Checking /recommend"
$recPayload = @{
    message = "I am from data science domain and know python"
} | ConvertTo-Json
Invoke-RestMethod -Uri "$baseUrl/recommend" -Method POST -ContentType "application/json" -Body $recPayload | ConvertTo-Json -Depth 5

Write-Host "Checking /startup/match"
$matchPayload = @{
    skills = @("python", "sql", "communication")
} | ConvertTo-Json
Invoke-RestMethod -Uri "$baseUrl/startup/match" -Method POST -ContentType "application/json" -Body $matchPayload | ConvertTo-Json -Depth 5
