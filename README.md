
# Minimal LLM Agent Architecture  
Go BFA + Python Agent (LangGraph + RAG) + OpenTelemetry + Jaeger

Este projeto demonstra uma **arquitetura mínima de referência para agentes baseados em LLM**, incluindo:

- BFA (Backend for Frontend) em Go
- Agent Service em Python (FastAPI + LangGraph)
- RAG (Retrieval Augmented Generation) com FAISS
- Observabilidade com OpenTelemetry + Jaeger
- Guardrails básicos de segurança
- Separação clara entre gateway e camada de IA

⚠️ Este projeto é um **MVP educacional**, não uma solução pronta para produção.

---

# Arquitetura

## Diagrama arquitetural

Client → BFA (Go) → Agent Service (FastAPI) → LangGraph Workflow → RAG (FAISS) + LLM (OpenAI)
                                          ↓
                                   OpenTelemetry
                                          ↓
                                       Jaeger

---

# Fluxo do agente (LangGraph)

1. guard_input  
2. pii_redact  
3. retrieve  
4. generate  
5. guard_output  

Fluxo:

Start → GuardInput → PiiRedact → Retrieve → Generate → GuardOutput → End

---

# Estrutura do projeto

infra-local/
    docker-compose.yml

bfa-go/
    cmd/api/main.go
    go.mod

agent-py/
    app.py
    graph.py

    rag/
        faiss_store.py

    security/
        guards.py
        pii.py

    observability/
        otel.py

---

# Como rodar localmente

## 1. Subir Jaeger

cd infra-local
docker compose up -d

Abrir UI:

http://localhost:16686

---

## 2. Rodar Agent (Python)

cd agent-py
cp .env.example .env

Adicionar chave OpenAI:

OPENAI_API_KEY=YOUR_KEY

Criar ambiente virtual:

python -m venv .venv

Ativar:

Windows
.venv\Scripts\activate

Linux/Mac
source .venv/bin/activate

Instalar dependências:

pip install -r requirements.txt

Rodar API:

uvicorn app:app --port 9000

---

## 3. Rodar BFA

cd ../bfa-go
go mod tidy
go run ./cmd/api

Servidor disponível:

http://localhost:8080

---

## 4. Testar requisição

curl -X POST http://localhost:8080/v1/agent/invoke -H "Content-Type: application/json" -d '{
 "customer_id":"123",
 "profile":{
  "name":"Cliente PJ",
  "question":"Quero reduzir custos e melhorar margem"
 },
 "transactions":[]
}'

---

# Como rodar testes

Testes sugeridos:

Testes unitários
- security/guards
- security/pii
- rag/faiss_store

Ferramenta recomendada:

pytest

Executar:

pytest tests/

Testes de integração podem simular fluxo completo:

BFA → Agent → RAG → LLM

---

# Principais decisões arquiteturais

Separação BFA e Agent  
Permite desacoplar camada de API pública da lógica de IA.

LangGraph para orquestração  
Define fluxo explícito do agente e facilita evolução.

FAISS local  
Simplicidade para MVP sem dependências externas.

OpenTelemetry  
Padrão aberto de observabilidade.

Jaeger  
Ferramenta open source para visualização de traces.

---

# Trade-offs assumidos

FAISS local
- não escala horizontalmente

Guardrails heurísticos
- baseados em regex

Embeddings OpenAI
- dependência externa
- custo por requisição

Observabilidade mínima
- sem dashboards avançados

---

# O que faria diferente em produção

Segurança
- autenticação JWT
- rate limiting

RAG
- chunking e metadata
- reranking

Observabilidade
- logs estruturados
- alertas

Infraestrutura
- CI/CD
- autoscaling

---

# Estratégia de deploy

Arquitetura típica:

API Gateway
   │
Load Balancer
   │
BFA (Go)
   │
Agent Service (Python)
   │
Vector Database
   │
LLM Provider

---

# Considerações AWS

Possível stack:

BFA → ECS / EKS  
Agent → ECS / EKS  
Vector DB → OpenSearch ou pgvector  
Tracing → AWS X-Ray  
Logs → CloudWatch

---

# Arquitetura event-driven

Quando necessário:

Client → API Gateway → Queue → Agent Workers → Vector DB

Benefícios:

- desacoplamento
- escalabilidade
- processamento assíncrono

---

# Escalabilidade

BFA
- stateless

Agent
- stateless

Vector store
- migrar para banco distribuído

LLM
- provider com auto-scaling

---

# Evolução futura

Adicionar:

- memória de conversação
- tool calling
- guardrails avançados
- RAG híbrido
- embeddings locais
- deploy em Kubernetes

