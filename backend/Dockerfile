# rasid-api. Build context is backend/ (D42):  docker build -t rasid-api backend
# Secrets come from the environment and the PII patterns are mounted read-only; neither is in the image.

FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /src

# Project files first, so the restore layer is reused while only code changes.
COPY global.json Directory.Build.props Directory.Packages.props .editorconfig ./
COPY src/Rasid.Domain/Rasid.Domain.csproj src/Rasid.Domain/
COPY src/Rasid.Application/Rasid.Application.csproj src/Rasid.Application/
COPY src/Rasid.Infrastructure/Rasid.Infrastructure.csproj src/Rasid.Infrastructure/
COPY src/Rasid.Api/Rasid.Api.csproj src/Rasid.Api/
RUN dotnet restore src/Rasid.Api/Rasid.Api.csproj

COPY src/ src/
RUN dotnet publish src/Rasid.Api/Rasid.Api.csproj -c Release --no-restore -o /out /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS runtime
WORKDIR /app

# The only folder the app may write to (uploaded images).
RUN mkdir -p /app/tmp && chown "$APP_UID" /app/tmp

COPY --from=build /out ./

ENV RASID_TEMP_DIR=/app/tmp \
    RASID_PII_PATTERNS_PATH=/app/contracts/pii/patterns.json

EXPOSE 8080

# The non-root user that ships with the .NET images.
USER $APP_UID

ENTRYPOINT ["dotnet", "Rasid.Api.dll"]
