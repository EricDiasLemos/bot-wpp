# Deploy com Docker

## Requisitos

- Docker
- Docker Compose
- Porta `5000` liberada na VM

## Subir a aplicacao

No diretorio do projeto:

```bash
docker compose up --build -d
```

## Ver logs

API:

```bash
docker compose logs -f api
```

Bot:

```bash
docker compose logs -f bot
```

## Acessar o QR

No navegador:

```text
http://IP_DA_VM:5000/qr/view
```

JSON do estado do QR:

```text
http://IP_DA_VM:5000/qr
```

## Persistencia

Os volumes abaixo guardam a sessao do WhatsApp e cache do navegador:

- `whatsapp_auth`
- `whatsapp_cache`

Se a VM reiniciar, a sessao tende a permanecer autenticada.

## Parar a aplicacao

```bash
docker compose down
```

## Observacoes

- O link `/qr/view` nao deve ser exposto publicamente sem protecao.
- Em producao, coloque um proxy reverso com HTTPS na frente da porta `5000`.
