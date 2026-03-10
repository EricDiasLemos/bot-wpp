# Bot WhatsApp + API Python

Este projeto conecta um bot do WhatsApp com uma API Python.

Hoje ele ja suporta:

- bot WhatsApp com `whatsapp-web.js`
- API Flask para processar mensagens
- pagina HTML para visualizar o QR de autenticacao
- execucao local
- estrutura inicial para execucao com Docker em uma VM

## Estado atual

Arquivos principais:

- `index.js`: bot do WhatsApp
- `api.py`: API Flask e pagina do QR
- `docker-compose.yml`: composicao para VM com Docker

Fluxo atual:

```text
Usuario no WhatsApp
        |
        v
index.js recebe mensagem
        |
        v
index.js envia POST para /mensagem
        |
        v
api.py processa a mensagem
        |
        v
api.py devolve resposta JSON
        |
        v
index.js responde no WhatsApp
```

Fluxo atual do QR:

```text
index.js inicia sessao WhatsApp
        |
        v
evento "qr" e disparado
        |
        v
index.js gera QR em imagem
        |
        v
index.js envia estado para /bot/qr
        |
        v
api.py salva QR em memoria
        |
        +-----------------------> GET /qr
        |
        +-----------------------> GET /qr/view
```

## Como rodar hoje

### Local

API:

```powershell
python api.py
```

Bot:

```powershell
$env:Path = "C:\Program Files\nodejs;" + $env:Path
node index.js
```

QR:

```text
http://127.0.0.1:5000/qr/view
```

### Docker em VM

```bash
docker compose up --build -d
```

QR:

```text
http://IP_DA_VM:5000/qr/view
```

## Limites da arquitetura atual

A estrutura atual serve para um unico cliente por vez.

Limites:

- existe apenas uma sessao WhatsApp ativa por processo
- existe apenas um `qr_state` em memoria
- nao ha banco de dados
- o estado do QR nao e multi-tenant
- o acesso ao QR ainda nao possui protecao
- o fluxo administrativo ainda nao separa clientes

Fluxo real do problema atual:

```text
1 sessao WhatsApp
1 QR em memoria
1 pagina /qr/view
1 estado global
```

Isso significa que, se houver varios clientes, um cliente sobrescreve o estado do outro.

## Objetivo futuro

Transformar o sistema em uma plataforma multi-cliente com sessoes isoladas por `client_id`.

Conceito:

- cada cliente possui seu proprio `client_id`
- cada cliente possui sua propria sessao WhatsApp
- cada cliente possui seu proprio QR
- cada cliente possui seu proprio link autenticado
- cada cliente possui suas configuracoes, mensagens e status

## Arquitetura alvo

Arquitetura final recomendada:

```text
                      +----------------------+
                      |     Front/Admin      |
                      | painel / operacao    |
                      +----------+-----------+
                                 |
                                 v
                      +----------------------+
                      |      API Central     |
                      | clientes, QR, status |
                      +----------+-----------+
                                 |
                +----------------+----------------+
                |                                 |
                v                                 v
      +--------------------+            +--------------------+
      | Session Manager    |            | PostgreSQL         |
      | gerencia sessoes   |            | estado persistente |
      +---------+----------+            +--------------------+
                |
                v
      +-----------------------------+
      | Workers WhatsApp            |
      | uma ou varias sessoes       |
      +---------------+-------------+
                      |
                      v
              +---------------+
              | WhatsApp Web  |
              +---------------+
```

Quando crescer:

```text
API Central
   |
   +--> Redis / fila
   |
   +--> varios workers de sessao
   |
   +--> PostgreSQL
```

## Evolucao por fases

### Fase 0: Atual

Caracteristicas:

- 1 bot Node
- 1 API Flask
- 1 sessao WhatsApp
- 1 QR global
- sem banco

Fluxograma:

```text
WhatsApp
   |
   v
index.js
   |
   +--> /mensagem -> api.py
   |
   +--> /bot/qr -> api.py
```

Quando usar:

- prova de conceito
- homologacao inicial
- poucos testes

Riscos:

- nao escala para varios clientes
- perde estado se a aplicacao reiniciar
- QR nao separado por cliente

### Fase 1: Multi-cliente basico

Objetivo:

Separar o sistema por `client_id`, ainda com persistencia simples.

Mudancas:

- criar `client_id`
- trocar estado global por estado por cliente
- criar um `Map<clientId, Client>`
- gerar `LocalAuth` separado por cliente
- criar rotas por cliente

Rotas sugeridas:

- `POST /clients`
- `GET /clients`
- `POST /clients/:clientId/session/start`
- `POST /clients/:clientId/session/stop`
- `GET /clients/:clientId/session/status`
- `GET /clients/:clientId/qr`
- `GET /clients/:clientId/qr/view`

Fluxograma:

```text
Admin cria cliente
      |
      v
API cria client_id
      |
      v
Session Manager inicia sessao daquele client_id
      |
      v
WhatsApp gera QR
      |
      v
QR fica vinculado ao client_id
      |
      v
Cliente acessa /clients/{client_id}/qr/view
```

Estrutura conceitual:

```text
Map<clientId, WhatsAppClient>
Map<clientId, QrState>
Map<clientId, AtendimentoState>
```

Quando usar:

- primeiros clientes reais
- volume ainda controlado

Riscos:

- ainda depende muito de memoria
- reinicios exigem mais cuidado

### Fase 2: Persistencia real

Objetivo:

Colocar estado duravel e rastreavel em banco.

Tecnologia sugerida:

- PostgreSQL

Tabelas minimas:

- `clients`
- `sessions`
- `client_access_tokens`
- `messages`

Fluxograma:

```text
Cliente criado
    |
    v
registro salvo em clients
    |
    v
sessao criada em sessions
    |
    v
QR/status atualizados no banco
    |
    v
pagina /qr/view le estado persistido
```

Beneficios:

- historico confiavel
- auditoria
- reinicio mais seguro
- base para multiplos workers

### Fase 3: Links externos seguros

Objetivo:

Permitir acesso do cliente ao QR de forma segura.

Mudancas:

- criar token por cliente
- token com expiracao
- validar token no acesso publico

Rota publica sugerida:

- `GET /public/clients/:clientId/qr/view?token=...`

Fluxograma:

```text
Operador solicita link de autenticacao
       |
       v
API gera token temporario
       |
       v
cliente recebe URL assinada
       |
       v
cliente abre pagina do QR
       |
       v
API valida token antes de mostrar QR
```

Beneficios:

- QR nao fica publico
- acesso expira
- melhor seguranca operacional

### Fase 4: Session Manager dedicado

Objetivo:

Separar a gestao de sessoes WhatsApp da API HTTP.

Novo desenho:

- API cuida de rotas e banco
- Session Manager cuida de criar/parar/reconectar sessoes

Fluxograma:

```text
API recebe comando para iniciar sessao
        |
        v
envia comando ao Session Manager
        |
        v
Session Manager cria Client(client_id)
        |
        v
eventos de QR/status sao enviados para API/banco
```

Beneficios:

- menos acoplamento
- mais controle de ciclo de vida
- base para escalar horizontalmente

### Fase 5: Filas e workers

Objetivo:

Evitar que tudo dependa de um unico processo.

Tecnologia sugerida:

- Redis
- BullMQ

Uso da fila:

- iniciar sessao
- parar sessao
- reiniciar sessao
- enviar mensagens
- processar eventos

Fluxograma:

```text
API recebe acao
    |
    v
publica job em fila
    |
    v
worker consome job
    |
    v
worker executa acao na sessao
    |
    v
resultado volta para banco/API
```

Beneficios:

- maior resiliencia
- melhor distribuicao de carga
- isolamento entre tarefas

### Fase 6: Escala horizontal

Objetivo:

Distribuir clientes entre varios workers/containers.

Desenho:

```text
                +----------------+
                | API Central    |
                +-------+--------+
                        |
                        v
                +----------------+
                | Redis / Fila   |
                +-------+--------+
                        |
       +----------------+----------------+
       |                                 |
       v                                 v
+--------------+                 +--------------+
| Worker 1     |                 | Worker 2     |
| clientes A-M |                 | clientes N-Z |
+--------------+                 +--------------+
```

Evolucao futura:

- sharding de sessoes
- observabilidade
- autoscaling
- Kubernetes, se fizer sentido

## Estrutura de codigo recomendada

Para sair do estado atual e evoluir bem, uma organizacao recomendada seria:

```text
src/
  server.js
  session-manager.js
  whatsapp-session.js
  routes/
    clients.js
    sessions.js
    qr.js
  services/
    client-service.js
    session-service.js
    qr-service.js
  repositories/
    client-repository.js
    session-repository.js
  db/
    connection.js
```

Papeis:

- `server.js`: sobe a API
- `session-manager.js`: controla multiplas sessoes
- `whatsapp-session.js`: encapsula uma sessao do `whatsapp-web.js`
- `routes`: endpoints HTTP
- `services`: regra de negocio
- `repositories`: acesso ao banco
- `db`: conexao e configuracao

## Modelo de dados recomendado

### clients

- `id`
- `name`
- `slug`
- `status`
- `created_at`

### sessions

- `id`
- `client_id`
- `status`
- `phone_number`
- `last_qr_text`
- `last_qr_data_url`
- `last_qr_generated_at`
- `connected_at`
- `last_seen_at`

### client_access_tokens

- `id`
- `client_id`
- `token_hash`
- `expires_at`
- `created_at`

### messages

- `id`
- `client_id`
- `session_id`
- `direction`
- `from_number`
- `body`
- `created_at`

## Estados recomendados para a sessao

Padronize os status:

- `created`
- `starting`
- `qr_pending`
- `connected`
- `auth_failed`
- `disconnected`
- `stopped`

Fluxograma de estado:

```text
created
   |
   v
starting
   |
   +--> qr_pending
   |       |
   |       v
   |   connected
   |
   +--> auth_failed
   |
   +--> disconnected
   |
   +--> stopped
```

## Estrategia recomendada para implementar

Ordem ideal:

1. criar `client_id`
2. mudar o bot para suportar varias sessoes
3. mudar QR e status para serem por cliente
4. criar endpoints por cliente
5. adicionar PostgreSQL
6. adicionar token para link externo
7. separar Session Manager
8. adicionar Redis/fila
9. distribuir entre varios workers

## Recomendacao pratica

Se o objetivo e crescer sem exagerar complexidade cedo demais:

Comece por:

- Fase 1
- Fase 2
- Fase 3

Isso ja resolve:

- multiplos clientes
- links independentes de QR
- persistencia
- seguranca basica

Sem precisar ainda de:

- Kubernetes
- uma VM por cliente
- infraestrutura excessiva

## O que nao fazer

Evite estas decisoes no inicio:

- uma VM por cliente sem necessidade real
- estado apenas em memoria
- QR publico sem token
- uma unica sessao global para todos os clientes
- acoplamento forte entre API HTTP e ciclo de vida das sessoes

## Proximo passo sugerido

O proximo passo tecnico mais coerente e implementar a Fase 1:

- introduzir `client_id`
- trocar sessao unica por multiplas sessoes
- expor rotas `/clients/:clientId/...`

Depois disso, a Fase 2 com PostgreSQL passa a ser natural.
