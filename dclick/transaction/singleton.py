# std
import os
from typing import Any, Literal
# interno
from dclick.transaction.sdk import (
    create_transaction,
    TransactionStatus,
    FinalTransactionStatus,
    TransactionItemStatus,
    Transaction as T
)

STATUS = Literal["success", "failed", "partially_completed"]

class TransactionSingleton:
    """Instância única de uma `Transaction` do `Runner` para o caso onde seja necessário manipular por diversos locais no código
    - Caso não seja iniciado pelo Runner, os métodos não irão apresentar erro
    - Não é necessário instanciar o `TransactionSingleton()` pois os métodos são estáticos

    ## Utilização
    ```python
    from dclick.transaction import TransactionSingleton

    def processar() -> None:
        try:
            ...
            TransactionSingleton.adicionar_item(mensagem="", nf_gerada=123, xpto="")
            ...
            TransactionSingleton.finalizar(status="success", mensagem="")
        except Exception:
            TransactionSingleton.finalizar(status="failed", mensagem="")

    def main() -> None:
        TransactionSingleton.iniciar(chave="", descricao="", total_itens=1)
        processar()
    ```
    """

    t: T | None = None

    @staticmethod
    def iniciar (*, chave: str,
                    descricao: str,
                    total_itens: int | None = None,
                    id_solicitacao: str | None = None) -> None:
        """Iniciar uma nova transação com a `chave` e `descrição`
        - `total_itens` é usado para estimar a porcentagem de execução
        - `total_itens=None` caso não seja possível quantificar antes da execução
        - `id_solicitacao` para associar a uma solicitação da central de processamento
        - `AssertionError` caso não seja sido criado corretamente"""
        if os.getenv("RUNNER_PROGRESS_URL") is None:
            return print("<dclick.transaction> 'Transação não iniciada, variável do RUNNER não detectada'")
        transaction = create_transaction(key = chave,
                                         label = descricao,
                                         total_items = total_itens,
                                         request_id = id_solicitacao,
                                         status = TransactionStatus.RUNNING)
        result = transaction.creation_result
        assert result is not None and result.ok, f"Falha ao iniciar uma Transação no Runner: {result}"
        TransactionSingleton.t = transaction

    @staticmethod
    def adicionar_item (mensagem: str, *, sucesso: bool = True, **metadata: Any) -> None:
        """Adicionar um item com a `mensagem` e `status` de sucesso ou erro
        - `metadata` como argumentos nomeados para aparecerem no Runner"""
        if TransactionSingleton.t is None: return
        TransactionSingleton.t.add_item(status = TransactionItemStatus.SUCCESS
                                                 if sucesso else
                                                 TransactionItemStatus.ERROR,
                                        message = mensagem,
                                        value = metadata)

    @staticmethod
    def finalizar (mensagem: str, *, status: STATUS = "success") -> None:
        """Finalziar a transação, caso tenha sido iniciada, com o `status` e `mensagem` de fim
        - Finalizado automaticamente com `status` de acordo com os itens adicionados"""
        if TransactionSingleton.t is None: return
        TransactionSingleton.t.finish(status=FinalTransactionStatus(status), message=mensagem)
        TransactionSingleton.t = None

__all__ = ["TransactionSingleton"]