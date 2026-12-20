"""Lista monitorowanych kryptowalut i słowa, po których rozpoznajemy je w wiadomościach.

`names` porównywane są bez względu na wielkość liter.
`tickers` porównywane są z rozróżnieniem wielkości liter, bo wiele symboli to zwykłe
słowa angielskie (SOL, DOT, LINK, TON); dopuszczamy też zapis z dolarem, np. $SOL.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CoinInfo:
    symbol: str
    name: str
    names: tuple[str, ...]
    tickers: tuple[str, ...] = field(default_factory=tuple)


CATALOG: list[CoinInfo] = [
    CoinInfo("BTC", "Bitcoin", ("bitcoin",), ("BTC",)),
    CoinInfo("ETH", "Ethereum", ("ethereum", "ether"), ("ETH",)),
    CoinInfo("BNB", "BNB", ("binance coin", "bnb chain"), ("BNB",)),
    CoinInfo("SOL", "Solana", ("solana",), ("SOL",)),
    CoinInfo("XRP", "XRP", ("ripple",), ("XRP",)),
    CoinInfo("DOGE", "Dogecoin", ("dogecoin",), ("DOGE",)),
    CoinInfo("ADA", "Cardano", ("cardano",), ("ADA",)),
    CoinInfo("TRX", "TRON", ("tron network", "justin sun"), ("TRX", "TRON")),
    CoinInfo("AVAX", "Avalanche", ("avalanche",), ("AVAX",)),
    CoinInfo("LINK", "Chainlink", ("chainlink",), ("LINK",)),
    CoinInfo("DOT", "Polkadot", ("polkadot",), ("DOT",)),
    CoinInfo("LTC", "Litecoin", ("litecoin",), ("LTC",)),
    CoinInfo("TON", "Toncoin", ("toncoin", "the open network"), ("TON",)),
    CoinInfo("SUI", "Sui", ("sui network",), ("SUI",)),
    CoinInfo("PEPE", "Pepe", ("pepecoin",), ("PEPE",)),
]

BY_SYMBOL = {c.symbol: c for c in CATALOG}
