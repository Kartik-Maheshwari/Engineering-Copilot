# AI Engineering Copilot

A production-oriented **AI Engineering Copilot** that understands software projects, GitHub repositories, technical documentation, and developer profiles, and uses LLMs, RAG, tool calling, and serverless AWS infrastructure to answer technical questions and assist with software engineering tasks.

The project is designed as a **publicly accessible portfolio application** with strict usage limits so that the application can remain free or extremely low-cost to operate.

---

## 1. Project Goal

Build and publicly deploy an AI-powered engineering assistant that can understand a software repository and answer questions about:

- Project architecture
- Source code
- APIs
- Dependencies
- Documentation
- Configuration
- Development decisions
- Potential bugs
- Performance issues
- Testing
- Interview questions based on the project

Example:

> "Explain the architecture of this repository."

> "Where is authentication implemented?"

> "Which API handles user registration?"

> "What happens when an order is created?"

> "Find potential performance bottlenecks."

> "Generate interview questions based on this project."

> "Explain this repository as if I'm preparing for an SDE interview."

The application should provide **grounded answers with source/file references whenever possible**.

---

# 2. Core Objectives

The project should demonstrate practical knowledge of:

### GenAI

- LLM integration
- Prompt engineering
- RAG
- Embeddings
- Semantic search
- Context management
- Tool calling
- Agentic workflows
- Structured LLM outputs
- Hallucination mitigation
- LLM provider abstraction
- Evaluation

### Backend

- Python
- REST APIs
- API design
- Authentication
- Rate limiting
- Async/background processing
- Error handling
- Logging
- Caching where useful

### AWS

- API Gateway
- AWS Lambda
- S3
- DynamoDB
- CloudFront or Amplify
- CloudWatch
- IAM
- AWS Secrets Manager / Parameter Store where appropriate

### Software Engineering

- Clean architecture
- Modular design
- Testing
- CI/CD
- Infrastructure as Code
- Docker where useful
- Documentation
- Monitoring

---

# 3. Important Requirement: Keep the Public Demo Free

The application must be designed for a **public portfolio demo**.

The project must NOT assume unlimited paid LLM inference.

Initial architecture should use:

### LLM

**Google Gemini API Free Tier**

The LLM provider must be abstracted so that Amazon Bedrock or another provider can be added later.

Example:

```text
LLMProvider
    |
    +-- GeminiProvider
    |
    +-- BedrockProvider
    |
    +-- Local/OllamaProvider
```

The application must have application-level limits.

Example initial limits:

```text
Anonymous users:
5 AI requests/day

Authenticated users:
20 AI requests/day

Maximum input:
2,000 tokens

Maximum output:
800 tokens

Maximum repository size:
Configurable

Maximum indexed files:
Configurable
```

These values are configurable and should be adjusted after testing.

The application must never expose the Gemini API key to the frontend.

---

# 4. High-Level Architecture

Initial target architecture:

```text
                    ┌──────────────────┐
                    │   React Frontend  │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │ CloudFront /      │
                    │ Amplify Hosting   │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   API Gateway     │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   AWS Lambda      │
                    │   Python Backend  │
                    └────────┬─────────┘
                             │
             ┌───────────────┼────────────────┐
             │               │                │
             ▼               ▼                ▼
       ┌──────────┐    ┌───────────┐   ┌────────────┐
       │ DynamoDB │    │    S3     │   │ Gemini API │
       └──────────┘    └───────────┘   └────────────┘
                             │
                             ▼
                     Repository Data
                             │
                             ▼
                     Embedding / RAG
```

The architecture should evolve as the project becomes more sophisticated.

---

# 5. Initial Features

## Phase 1 — Basic AI Assistant

Implement:

- React frontend
- Python backend
- Gemini API integration
- Basic chat interface
- Secure API key handling
- API Gateway
- Lambda
- CloudWatch logging
- Basic error handling
- Request limits

At this point the application should already be deployable.

---

# 6. Phase 2 — GitHub Repository Analysis

Allow the user to provide a public GitHub repository URL.

Example:

```text
https://github.com/user/project
```

The backend should:

1. Validate the URL.
2. Retrieve repository metadata.
3. Retrieve repository files.
4. Ignore unnecessary files.
5. Extract relevant source code.
6. Build a project representation.
7. Store/index the data.
8. Allow users to ask questions about the repository.

Example ignored files/directories:

```text
.git/
node_modules/
__pycache__/
dist/
build/
.venv/
venv/
coverage/
*.lock
large binary files
```

The exact ignore strategy should be configurable.

---

# 7. Phase 3 — RAG

Implement a proper RAG pipeline.

Target pipeline:

```text
GitHub Repository
       │
       ▼
File Collection
       │
       ▼
Code / Document Cleaning
       │
       ▼
Chunking
       │
       ▼
Embeddings
       │
       ▼
Vector Store
       │
       ▼
Retriever
       │
       ▼
Relevant Context
       │
       ▼
Gemini
       │
       ▼
Grounded Answer
```

The system should support metadata such as:

```text
repository
file_path
language
file_type
chunk_id
function/class
line information where available
```

---

# 8. Vector Database

The initial vector-storage implementation should prioritize free/low-cost operation.

Possible options:

### Development

- FAISS
- Chroma
- local vector database

### Production

Evaluate:

- Qdrant Cloud free tier
- OpenSearch Serverless
- DynamoDB + external vector solution
- S3-backed indexing
- another appropriate low-cost option

Do not introduce an expensive managed vector database without evaluating its cost first.

The final choice should be based on:

- cost
- AWS compatibility
- scalability
- complexity
- interview value

---

# 9. Embeddings

The embedding layer must also be provider-agnostic.

Example:

```text
EmbeddingProvider
       |
       +-- GeminiEmbeddingProvider
       |
       +-- LocalEmbeddingProvider
       |
       +-- BedrockEmbeddingProvider
```

The implementation should allow the embedding provider to be changed through configuration.

Do not tightly couple the RAG pipeline to one embedding provider.

---

# 10. Phase 4 — Code-Aware Retrieval

Generic text chunking is not enough.

The system should eventually understand:

- functions
- classes
- methods
- imports
- API routes
- configuration files
- README files
- dependency files
- relationships between files

For example:

```text
app.py
 ├── create_app()
 ├── /login
 └── /users

services/
 └── user_service.py
       ├── create_user()
       └── get_user()

models/
 └── user.py
```

The retrieval system should use metadata and structural information to improve answers.

---

# 11. Phase 5 — Developer Tools

Add tools that the LLM can invoke.

Potential tools:

### Repository Search

```text
search_repository(query)
```

### File Retrieval

```text
get_file(path)
```

### Symbol Search

```text
find_function(name)
```

### Dependency Analysis

```text
get_dependencies()
```

### Repository Structure

```text
get_repository_tree()
```

### Documentation Search

```text
search_documentation(query)
```

The LLM should decide when a tool is necessary.

---

# 12. Phase 6 — Agentic Workflow

Introduce an agentic architecture only after the basic RAG system works.

Possible flow:

```text
                  User Question
                        │
                        ▼
                 Intent Analysis
                        │
              ┌─────────┼─────────┐
              │         │         │
              ▼         ▼         ▼
             RAG      Tool      General
           Search     Calling     LLM
              │         │         │
              └─────────┼─────────┘
                        ▼
                   Answer Agent
                        │
                        ▼
                 Source Validation
                        │
                        ▼
                   Final Answer
```

The agent should be able to determine whether a question requires:

- repository retrieval
- documentation retrieval
- code search
- dependency inspection
- general reasoning

---

# 13. Phase 7 — Interview Mode

Add a dedicated interview feature.

Example:

```text
Repository:
my-backend-project

Interview Mode:
Backend SDE

Difficulty:
Medium
```

The system generates questions based on the actual repository.

Examples:

> Why did you use Redis here?

> How would this API scale to 10,000 requests/second?

> What happens if the database is unavailable?

> Where could race conditions occur?

> How would you improve this architecture?

The user can answer and receive AI feedback.

This feature should use repository context rather than generating generic interview questions.

---

# 14. Phase 8 — Architecture Analysis

Allow the user to ask:

> "Explain the architecture of this project."

The system should produce:

- component explanation
- request flow
- dependency relationships
- potential bottlenecks
- scalability concerns
- security concerns
- suggested improvements

Optionally generate a Mermaid diagram:

```mermaid
graph TD
    Client --> API
    API --> Service
    Service --> Database
    Service --> Cache
```

---

# 15. Phase 9 — Code Review

Add:

```text
Review this repository
```

The system should identify potential:

- bugs
- security problems
- performance issues
- code smells
- duplicated logic
- missing validation
- missing error handling
- poor API design
- scalability problems

The system must clearly distinguish:

```text
Confirmed issue
Potential issue
Suggestion
```

It must not present speculative findings as facts.

---

# 16. Phase 10 — Production Engineering

Add:

### Rate limiting

```text
IP/user → request counter → limit
```

### Authentication

Potentially use:

- Amazon Cognito

### Monitoring

Use:

- CloudWatch
- structured logs
- request latency
- LLM latency
- errors
- token usage
- request count

### Cost monitoring

Track:

```text
requests/day
requests/user
LLM calls
input tokens
output tokens
estimated cost
```

---

# 17. Security Requirements

Never expose:

```text
GEMINI_API_KEY
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
```

in frontend code.

Secrets must be stored securely.

The frontend should communicate only with the backend/API.

The backend should enforce:

- input validation
- URL validation
- request limits
- repository size limits
- file size limits
- timeout limits
- output limits

Do not allow arbitrary shell commands from users.

Do not execute untrusted repository code.

Do not clone arbitrary repositories into persistent infrastructure without appropriate validation and limits.

---

# 18. AWS Infrastructure

Initial target:

```text
Frontend:
React + Vite

Hosting:
AWS Amplify or S3 + CloudFront

API:
API Gateway

Backend:
AWS Lambda + Python

Database:
DynamoDB

Files:
S3

Secrets:
AWS Secrets Manager / Parameter Store

Monitoring:
CloudWatch

Authentication:
Cognito (optional initially)

LLM:
Gemini API

Vector storage:
Free/low-cost option selected during implementation
```

Prefer serverless architecture.

Avoid permanently running EC2 instances unless there is a strong technical reason.

---

# 19. CI/CD

Implement GitHub Actions.

Potential pipeline:

```text
git push
   │
   ▼
GitHub Actions
   │
   ├── lint
   ├── unit tests
   ├── build frontend
   ├── package backend
   └── deploy
```

Infrastructure should eventually be reproducible using:

- AWS CDK
- Terraform
- or AWS SAM

Choose one after evaluating project complexity.

---

# 20. Testing

Implement tests for:

### Backend

- API validation
- rate limiting
- LLM provider
- repository ingestion
- chunking
- retrieval
- tools
- error handling

### RAG

Test:

- retrieval relevance
- context quality
- citation correctness
- hallucination cases

### Frontend

Test important user flows.

---

# 21. Evaluation

Do not rely only on subjective testing.

Create a small evaluation dataset:

```text
question
expected source
expected topic
acceptable answer
```

Measure things such as:

- retrieval accuracy
- answer relevance
- groundedness
- citation accuracy
- latency
- failure rate

Eventually create an evaluation script that can run automatically.

---

# 22. Cost Control

The application must be designed around free/low-cost usage.

Initial controls:

```text
Anonymous:
5 requests/day

Authenticated:
20 requests/day

Max input:
2,000 tokens

Max output:
800 tokens

Repository:
configurable size limit

Concurrent requests:
limited
```

The actual limits should be configurable through environment variables.

Example:

```text
MAX_REQUESTS_PER_DAY=5
MAX_INPUT_TOKENS=2000
MAX_OUTPUT_TOKENS=800
MAX_REPOSITORY_SIZE_MB=10
```

Never hardcode these values throughout the application.

---

# 23. LLM Provider Abstraction

Use a common interface.

Example conceptual design:

```python
class LLMProvider:

    def generate(
        self,
        prompt: str,
        context: list[str] | None = None,
    ):
        raise NotImplementedError
```

Providers:

```text
providers/
    base.py
    gemini.py
    bedrock.py
    ollama.py
```

The application should be able to switch providers through configuration.

Example:

```text
LLM_PROVIDER=gemini
```

Later:

```text
LLM_PROVIDER=bedrock
```

---

# 24. Repository Structure

Target structure:

```text
ai-engineering-copilot/
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── services/
│   │   ├── models/
│   │   ├── providers/
│   │   ├── rag/
│   │   ├── agents/
│   │   ├── tools/
│   │   └── config/
│   │
│   ├── tests/
│   └── requirements.txt
│
├── infrastructure/
│   └── ...
│
├── evaluation/
│   ├── dataset/
│   └── scripts/
│
├── docs/
│   ├── architecture.md
│   ├── decisions.md
│   └── api.md
│
├── .github/
│   └── workflows/
│
├── README.md
└── .gitignore
```

The exact structure can evolve as implementation progresses.

---

# 25. Development Principles

Follow these principles throughout development:

1. Do not over-engineer the first version.
2. Build a working vertical slice before adding advanced features.
3. Keep the LLM provider replaceable.
4. Keep AWS services modular.
5. Prefer serverless infrastructure.
6. Keep the public demo protected by usage limits.
7. Never expose secrets.
8. Do not execute untrusted user code.
9. Add tests before major refactors.
10. Document architectural decisions.
11. Track costs and usage.
12. Prefer measurable evaluation over subjective claims.

---

# 26. Development Milestones

## Milestone 0 — Planning

- [ ] Finalize architecture
- [ ] Select Gemini model
- [ ] Select embedding model
- [ ] Select vector database
- [ ] Select AWS deployment approach
- [ ] Define free-tier limits
- [ ] Define repository structure

## Milestone 1 — Basic AI Application

- [ ] React application
- [ ] Python backend
- [ ] Gemini integration
- [ ] API endpoint
- [ ] Basic chat UI
- [ ] Error handling
- [ ] Local development

## Milestone 2 — AWS Deployment

- [ ] Lambda
- [ ] API Gateway
- [ ] S3/frontend hosting
- [ ] CloudWatch
- [ ] Environment configuration
- [ ] Secure API key handling
- [ ] Public URL

## Milestone 3 — GitHub Integration

- [ ] GitHub URL validation
- [ ] Repository ingestion
- [ ] File filtering
- [ ] Repository metadata
- [ ] Repository storage

## Milestone 4 — RAG

- [ ] Chunking
- [ ] Embeddings
- [ ] Vector database
- [ ] Retrieval
- [ ] Context construction
- [ ] Grounded answers
- [ ] Citations

## Milestone 5 — Developer Tools

- [ ] Repository search
- [ ] File retrieval
- [ ] Symbol search
- [ ] Dependency analysis
- [ ] Tool calling

## Milestone 6 — Agent

- [ ] Intent classification
- [ ] Tool selection
- [ ] Agent loop
- [ ] Answer validation
- [ ] Failure handling

## Milestone 7 — Advanced Features

- [ ] Interview mode
- [ ] Architecture analysis
- [ ] Code review
- [ ] Mermaid architecture generation

## Milestone 8 — Production Engineering

- [ ] Authentication
- [ ] Rate limiting
- [ ] Monitoring
- [ ] Usage analytics
- [ ] CI/CD
- [ ] Infrastructure as Code
- [ ] Automated tests

## Milestone 9 — Evaluation

- [ ] RAG evaluation dataset
- [ ] Retrieval metrics
- [ ] Groundedness checks
- [ ] Latency measurements
- [ ] Cost measurements

## Milestone 10 — Portfolio

- [ ] Production README
- [ ] Architecture diagram
- [ ] Demo screenshots
- [ ] Demo video
- [ ] API documentation
- [ ] Deployment documentation
- [ ] Resume bullet points

---

# 27. Final Resume Goal

The final project should demonstrate:

```text
GenAI
 ├── LLM
 ├── RAG
 ├── Embeddings
 ├── Tool Calling
 ├── Agents
 └── Evaluation

Backend
 ├── Python
 ├── REST APIs
 ├── Async processing
 ├── Rate limiting
 └── Security

AWS
 ├── Lambda
 ├── API Gateway
 ├── S3
 ├── DynamoDB
 ├── CloudWatch
 └── CI/CD

Software Engineering
 ├── Testing
 ├── Architecture
 ├── IaC
 ├── Monitoring
 └── Cost optimization
```

Potential final resume description:

> **AI Engineering Copilot** — Built and deployed a serverless GenAI platform that analyzes GitHub repositories using RAG, semantic retrieval and tool-calling agents, enabling architecture analysis, code Q&A, code review and repository-specific interview preparation; deployed using AWS Lambda, API Gateway, S3 and DynamoDB with provider-agnostic LLM integration and public usage controls.

---

# 28. How ChatGPT Should Help With This Project

Build this project incrementally.

Do **not** implement the entire project at once.

For every milestone:

1. Explain the architecture before implementation.
2. Identify required files.
3. Implement the smallest working version.
4. Explain important code decisions.
5. Provide commands to run locally.
6. Provide tests.
7. Debug errors based on actual output.
8. Update documentation.
9. Only then proceed to the next milestone.

When choosing a technology, compare alternatives briefly and choose the simplest option that provides strong learning and resume value.

Do not introduce unnecessary frameworks.

Prioritize:

**working → tested → deployed → optimized → advanced**

over prematurely building a complex agentic architecture.

---
