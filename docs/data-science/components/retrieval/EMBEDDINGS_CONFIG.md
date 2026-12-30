# Embedding Configuration Validation

Scope: DS-T-002 and DS-T-007.
Reference: Rasid Architecture decision 33.

The loader reads the shared configuration without modifying it.

| Field | Validation |
|---|---|
| modelId | Nonblank string identifying the model |
| modelSlug | Nonempty ASCII lowercase letters, digits and hyphens |
| version | Nonblank string; no additional version syntax imposed |
| vectorSize | Positive integer; booleans rejected |

All four fields are required. Additional DE-owned fields remain accepted.
The runtime receives model_id, model_slug, version and vector_size.
Configuration errors use fixed messages without echoing field values.

Configuration validation runs before the injected runtime loader.
A valid configuration does not prove that assets are installed or that
the loaded model matches the declared identity and revision.
Real model loading and active-alias dimension checks remain required.

The health contract continues to expose activeModel as modelSlug.
No public contract, model choice or DE configuration is introduced here.
