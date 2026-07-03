"""
Automação - Emissão de Certidão Negativa (modo HEADLESS)
Portal GPI SEMFAZ - Prefeitura de Porto Velho

Fluxo:
1. Acessa o portal
2. Fecha o modal de "tour" de boas-vindas (se aparecer)
3. Clica em "Emissão de Documentos"
4. Seleciona "CERTIDÃO NEGATIVA"
5. Preenche o CNPJ
6. Clica em "Imprimir" -> o documento abre em uma aba nova -> salva o PDF

O portal pode recusar a emissão por regras de negócio (não é erro técnico), exibindo
um modal com ícone de "X" vermelho e botão "Fechar". Casos conhecidos:
  - "não foi possível emitir a Certidão Negativa de Débitos... pendências financeiras"
  - "as informações constantes em nossos cadastros não são suficientes..."
  - "Código de emissão não informado!"
Esses casos são capturados e sinalizados através da exceção ErroEmissaoDocumento.

Requisitos:
    pip install playwright
    playwright install chromium
    # Em servidores Linux sem dependências gráficas instaladas:
    playwright install-deps chromium
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeoutError

URL = "https://gpi-trb.portovelho.ro.gov.br/ServerExec/acessoBase/?idPortal=dbde30ec-cf59-4803-9653-00121a704021"
OUTPUT_DIR = Path("certidoes")
OUTPUT_DIR.mkdir(exist_ok=True)
DEBUG_DIR = Path("debug")
CNPJ = "04082624003333"

PRINT_OVERRIDE_SCRIPT = """
(function() {
    window.__printCalled = false;
    window.print = function() {
        window.__printCalled = true;
        if (window.onPrintTriggered) {
            window.onPrintTriggered();
        }
    };
})();
"""

# Trechos das mensagens de erro conhecidas exibidas pelo portal (usados como fallback
# caso o seletor genérico do ícone de erro não funcione).
MENSAGENS_ERRO_CONHECIDAS = [
    "não foi possível emitir",
    "não são suficientes para geração",
    "Código de emissão não informado",
]


class ErroEmissaoDocumento(Exception):
    """
    Levantada quando o portal exibe um modal de erro de negócio durante a emissão
    (ex.: pendência financeira, cadastro incompleto, campo obrigatório faltando).
    Isso é diferente de um erro técnico/timeout: significa que o portal respondeu
    normalmente, mas recusou a emissão do documento.
    """

    def __init__(self, mensagem: str):
        self.mensagem = mensagem.strip()
        super().__init__(self.mensagem)


async def fechar_tour_boas_vindas(page: Page, timeout_ms: int = 5000) -> None:
    """Fecha o modal 'Olá! A Página Principal está de cara nova...' se ele aparecer."""
    try:
        modal = page.get_by_text("Olá!", exact=True)
        await modal.wait_for(state="visible", timeout=timeout_ms)
        print("  -> Modal de boas-vindas detectado, fechando...")

        fechar_btn = page.locator("button.close, [aria-label='Close'], [aria-label='Fechar']").first
        await fechar_btn.click(timeout=timeout_ms)

        try:
            sim_btn = page.get_by_role("button", name="Sim")
            await sim_btn.wait_for(state="visible", timeout=3000)
            await sim_btn.click()
            print("  -> Confirmado encerramento do tour.")
        except Exception:
            pass

    except Exception:
        print("  -> Nenhum modal de boas-vindas encontrado, seguindo...")


async def verificar_modal_erro(page: Page, timeout_ms: int = 3000) -> Optional[str]:
    """
    Verifica se um modal de erro de negócio (ícone de "X" vermelho + botão "Fechar")
    apareceu na tela. Retorna o texto da mensagem, ou None se nenhum modal foi detectado
    dentro do timeout.
    """
    # 1) Tenta pelo ícone de erro (padrão SweetAlert2, comum nesse tipo de modal)
    seletores_icone_erro = [
        ".swal2-icon-error",
        ".swal2-icon.swal2-error",
        "[class*='icon-error']",
        "[class*='icon-danger']",
    ]

    for seletor in seletores_icone_erro:
        try:
            icone = page.locator(seletor).first
            await icone.wait_for(state="visible", timeout=timeout_ms)
            texto = None
            for container_sel in [".swal2-html-container", ".swal2-content", ".modal-body", ".modal-content"]:
                try:
                    texto = await page.locator(container_sel).first.inner_text(timeout=1500)
                    if texto and texto.strip():
                        break
                except Exception:
                    continue
            if texto and texto.strip():
                return texto.strip()
        except Exception:
            continue

    # 2) Fallback: procura diretamente pelo texto das mensagens conhecidas
    for trecho in MENSAGENS_ERRO_CONHECIDAS:
        try:
            elemento = page.get_by_text(trecho, exact=False).first
            await elemento.wait_for(state="visible", timeout=1000)
            texto = await elemento.inner_text()
            return texto.strip()
        except Exception:
            continue

    return None


async def fechar_modal_erro(page: Page, timeout_ms: int = 3000) -> None:
    """Fecha o modal de erro clicando no botão 'Fechar', se existir."""
    try:
        botao = page.get_by_role("button", name="Fechar").first
        await botao.click(timeout=timeout_ms)
    except Exception:
        pass


async def salvar_debug(page: Page, prefixo: str) -> None:
    """Salva screenshot + HTML da página atual na pasta debug/, para diagnóstico."""
    try:
        DEBUG_DIR.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        await page.screenshot(path=str(DEBUG_DIR / f"{prefixo}_{ts}.png"), full_page=True)
        (DEBUG_DIR / f"{prefixo}_{ts}.html").write_text(await page.content(), encoding="utf-8")
        print(f"  -> Screenshot/HTML salvos em: {DEBUG_DIR}/")
    except Exception:
        pass


async def emitir_certidao(headless: bool = True, timeout_ms: int = 30000) -> Path:
    async with async_playwright() as p:
        # Flags extras recomendadas para rodar headless em servidores/containers Linux
        browser = await p.chromium.launch(
            headless=headless,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
            ],
        )
        context = await browser.new_context(accept_downloads=True)
        await context.add_init_script(PRINT_OVERRIDE_SCRIPT)

        print_event = asyncio.Event()

        async def on_print_triggered():
            print_event.set()

        await context.expose_function("onPrintTriggered", on_print_triggered)

        page = await context.new_page()

        try:
            print(f"[1/6] Acessando {URL}")
            await page.goto(URL, wait_until="load", timeout=timeout_ms)
            await page.wait_for_timeout(3000)

            print("[2/6] Verificando modal de boas-vindas")
            await fechar_tour_boas_vindas(page)
            await page.wait_for_timeout(500)

            print("[3/6] Clicando em 'Emissão de Documentos'")
            try:
                card = page.get_by_text("Emissão de Documentos", exact=False).first
                await card.wait_for(state="visible", timeout=timeout_ms)
                await card.click()
            except Exception as e:
                print(f"ERRO ao localizar o card: {e}")
                await salvar_debug(page, "erro_card")
                raise

            print("[4/6] Selecionando 'CERTIDÃO NEGATIVA'")
            opcao = page.get_by_text("CERTIDÃO NEGATIVA", exact=False).first
            await opcao.wait_for(state="visible", timeout=timeout_ms)
            await opcao.click()

            print("[5/6] Preenchendo CNPJ")
            campo_cnpj = page.locator(
                'input.gwt-TextBox[placeholder="99.999.999/9999-999"]'
            ).first
            await campo_cnpj.wait_for(state="visible", timeout=timeout_ms)
            await campo_cnpj.click()
            await campo_cnpj.press_sequentially(CNPJ, delay=50)

            # Alguns cadastros incompletos disparam o modal de erro já nesta etapa
            # (ex.: "Código de emissão não informado!"), antes mesmo de clicar em Imprimir.
            erro_pre_impressao = await verificar_modal_erro(page, timeout_ms=1500)
            if erro_pre_impressao:
                print(f"  -> Portal recusou a emissão: {erro_pre_impressao}")
                await salvar_debug(page, "erro_negocio")
                await fechar_modal_erro(page)
                raise ErroEmissaoDocumento(erro_pre_impressao)

            print("[6/6] Clicando em 'Imprimir' e aguardando aba/documento")
            botao_imprimir = page.get_by_role("button", name="Imprimir")
            await botao_imprimir.wait_for(state="visible", timeout=timeout_ms)

            cnpj_limpo = "".join(filter(str.isdigit, CNPJ))
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            pdf_path = OUTPUT_DIR / f"certidao_negativa_{cnpj_limpo}_{timestamp}.pdf"

            # Escuta a abertura de uma nova aba sem bloquear (permite checar o modal de erro
            # em paralelo, já que nem sempre uma nova aba será aberta).
            nova_aba = {}

            def _on_new_page(p_new):
                nova_aba["page"] = p_new

            context.on("page", _on_new_page)

            await botao_imprimir.click()
            await page.wait_for_timeout(2000)

            # Verifica se o portal recusou a emissão (pendência financeira, cadastro
            # incompleto, etc.) em vez de abrir o documento.
            erro = await verificar_modal_erro(page, timeout_ms=2000)
            if erro:
                print(f"  -> Portal recusou a emissão: {erro}")
                await salvar_debug(page, "erro_negocio")
                await fechar_modal_erro(page)
                raise ErroEmissaoDocumento(erro)

            if "page" in nova_aba:
                doc_page = nova_aba["page"]
                await doc_page.wait_for_load_state("load", timeout=timeout_ms)
                print(f"  -> Aba nova aberta: {doc_page.url}")
            else:
                print("  -> Nenhuma aba nova detectada, usando a página atual.")
                doc_page = page

            await doc_page.wait_for_timeout(1500)

            # Segunda checagem: caso o erro apareça na própria aba do documento
            erro_doc = await verificar_modal_erro(doc_page, timeout_ms=1500)
            if erro_doc:
                print(f"  -> Portal recusou a emissão: {erro_doc}")
                await salvar_debug(doc_page, "erro_negocio")
                raise ErroEmissaoDocumento(erro_doc)

            salvo = False
            if doc_page.url and doc_page.url.lower() != "about:blank":
                try:
                    resp = await context.request.get(doc_page.url)
                    content_type = resp.headers.get("content-type", "").lower()
                    if "pdf" in content_type:
                        data = await resp.body()
                        pdf_path.write_bytes(data)
                        print(f"  -> PDF obtido diretamente da resposta HTTP ({content_type}).")
                        salvo = True
                except Exception as e:
                    print(f"  -> Download direto falhou ({e}), tentando print-to-pdf...")

            if not salvo:
                try:
                    await asyncio.wait_for(print_event.wait(), timeout=5)
                except asyncio.TimeoutError:
                    pass
                # page.pdf() só é suportado em modo headless do Chromium
                await doc_page.pdf(path=str(pdf_path), print_background=True, format="A4")
                print("  -> PDF gerado via print-to-pdf do Chromium.")

            print(f"PDF salvo em: {pdf_path}")
            return pdf_path

        except ErroEmissaoDocumento:
            # Erro de negócio (não técnico): já foi logado e o debug já foi salvo acima.
            # Repropaga para quem chamou a função decidir o que fazer (ex.: notificar,
            # marcar CNPJ como "com pendência" em uma planilha, etc.).
            raise

        except PlaywrightTimeoutError:
            await salvar_debug(page, "timeout")
            raise

        finally:
            # Garante que o browser feche mesmo se algo falhar no meio do caminho.
            # Importante em headless/servidor para não deixar processos Chromium presos.
            await browser.close()


if __name__ == "__main__":
    try:
        asyncio.run(emitir_certidao(headless=True))
    except ErroEmissaoDocumento as e:
        print(f"\nEmissão não realizada: {e.mensagem}")
        sys.exit(2)
