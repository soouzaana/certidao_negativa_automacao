# Automação de Emissão de Certidão Negativa - GPI SEMFAZ Porto Velho

<p align="center">
Automação em <strong>Python</strong> para emissão da <strong>Certidão Negativa de Débitos Municipais</strong> através do Portal GPI da Prefeitura de Porto Velho, utilizando <strong>Playwright</strong> para navegação automática e geração do documento em PDF.
</p>

---

## ✨ Funcionalidades

- Acesso automático ao Portal GPI
- Fechamento automático do tour de boas-vindas
- Navegação até "Emissão de Documentos"
- Emissão automática da Certidão Negativa
- Preenchimento automático do CNPJ
- Detecção de erros de negócio exibidos pelo portal
- Captura automática de screenshots e HTML para diagnóstico
- Geração do PDF via download direto ou Chromium Print-to-PDF
- Execução em modo Headless ou com navegador visível
- Logs detalhados durante toda a execução

---

## 📷 Fluxo da automação

```text
Portal GPI
      │
      ▼
Página inicial
      │
      ▼
Fecha o tour (se existir)
      │
      ▼
Emissão de Documentos
      │
      ▼
Seleciona Certidão Negativa
      │
      ▼
Preenche o CNPJ
      │
      ▼
Solicita emissão
      │
      ├── Erro de negócio
      │         │
      │         ▼
      │   Salva diagnóstico
      │
      └── Sucesso
                │
                ▼
         Download / Print PDF
```

---

## 📦 Estrutura

```text
.
├── certidoes/
│   └── certidao_negativa_xxxxxxxxx.pdf
│
├── debug/
│   ├── erro_negocio_xxxxx.png
│   ├── erro_negocio_xxxxx.html
│   ├── timeout_xxxxx.png
│   └── timeout_xxxxx.html
│
├── main.py
├── requirements.txt
└── README.md
```

---

## 📋 Pré-requisitos

Antes de executar a automação é necessário possuir:

- Python 3.11+
- Playwright
- Chromium instalado
- Ambiente virtual (recomendado)

---

## 🚀 Instalação

Crie um ambiente virtual:

```bash
python -m venv .venv
```

Ative o ambiente.

**Windows**

```bash
.venv\Scripts\activate
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Instale o navegador utilizado pelo Playwright:

```bash
playwright install chromium
```

Em servidores Linux também pode ser necessário executar:

```bash
playwright install-deps chromium
```

---

## ▶️ Como executar

Defina o CNPJ desejado no arquivo principal:

```python
CNPJ = "12.345.678/0001-90"
```

Execute:

```bash
python main.py
```

Também é possível executar em modo não headless para acompanhar toda a navegação:

```python
emitir_certidao(headless=False)
```

---

## 📄 Resultado

Quando a emissão for concluída com sucesso, será gerado automaticamente:

```text
certidoes/
└── certidao_negativa_12345678000190.pdf
```

Em caso de erro durante a emissão, serão gerados arquivos de diagnóstico:

```text
debug/
├── erro_negocio_20260703_143000.png
├── erro_negocio_20260703_143000.html
├── timeout_20260703_143500.png
└── timeout_20260703_143500.html
```

---

## 🛠️ Tecnologias

- Python 3.11+
- Playwright
- Chromium
- asyncio

---

## ✅ Recursos implementados

| Recurso | Status |
|---------|:------:|
| Navegação automática | ✅ |
| Fechamento do tour inicial | ✅ |
| Seleção automática do documento | ✅ |
| Preenchimento do CNPJ | ✅ |
| Tratamento de erros de negócio | ✅ |
| Captura de screenshots | ✅ |
| Captura de HTML para diagnóstico | ✅ |
| Geração automática de PDF | ✅ |
| Execução Headless | ✅ |
| Logs detalhados | ✅ |

---

## ⚠️ Tratamento de erros

A automação diferencia **erros técnicos** de **erros de negócio**.

Erros de negócio são respostas válidas do portal indicando que a certidão não pode ser emitida, por exemplo:

- Pendências financeiras;
- Cadastro incompleto;
- Código de emissão não informado.

Nesses casos, a automação salva automaticamente o HTML e uma captura de tela para facilitar a análise do problema.

---

## ⚠️ Observações

> [!WARNING]
> Esta automação depende da estrutura atual do Portal GPI da Prefeitura de Porto Velho. Alterações no HTML, no fluxo de navegação ou nas regras de emissão poderão exigir adaptações no código.

O PDF é obtido preferencialmente através da resposta HTTP do documento. Quando isso não é possível, a automação utiliza o recurso **Print-to-PDF** do Chromium em modo Headless, garantindo compatibilidade com diferentes cenários.

---

## 📄 Licença

Este projeto foi desenvolvido para utilização em projetos corporativos e automação de processos internos.
