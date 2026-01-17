import ccxt
import pandas as pd
import numpy as np
from backtesting import Backtest, Strategy
from backtesting.lib import crossover
from datetime import datetime, timedelta

# --- ESTRATÉGIA: SMA 8/24 CROSSOVER (1 ETH FIXO) ---
class SMA8_24_DayTrade(Strategy):
    fast_period = 8
    slow_period = 24
    lookback_stop = 24 
    
    def init(self):
        close = pd.Series(self.data.Close)
        self.sma8 = self.I(lambda x: x.rolling(self.fast_period).mean(), close, name="SMA_8")
        self.sma24 = self.I(lambda x: x.rolling(self.slow_period).mean(), close, name="SMA_24")

    def next(self):
        QTD = 1 # 1 ETH Fixo
        
        # COMPRA
        if crossover(self.sma8, self.sma24):
            stop_price = min(self.data.Low[-self.lookback_stop:])
            if stop_price >= self.data.Close[-1]: stop_price = self.data.Close[-1] * 0.995

            if self.position.is_short: self.position.close()
            self.buy(size=QTD, sl=stop_price)

        # VENDA
        elif crossover(self.sma24, self.sma8):
            stop_price = max(self.data.High[-self.lookback_stop:])
            if stop_price <= self.data.Close[-1]: stop_price = self.data.Close[-1] * 1.005

            if self.position.is_long: self.position.close()
            self.sell(size=QTD, sl=stop_price)

# --- DOWNLOADER BINANCE ---
def baixar_dados_binance(symbol, timeframe, dias):
    print(f"Baixando dados da Binance: {symbol} ({dias} dias)...")
    exchange = ccxt.binance()
    desde_data = datetime.now() - timedelta(days=dias)
    since = int(desde_data.timestamp() * 1000)
    all_candles = []
    
    while True:
        try:
            candles = exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=since, limit=1000)
            if not candles: break
            since = candles[-1][0] + 1
            all_candles += candles
            print(f"Baixadas {len(all_candles)} velas...", end='\r')
            if len(candles) < 1000: break
        except: break
            
    df = pd.DataFrame(all_candles, columns=['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], unit='ms')
    df = df.set_index('Timestamp')
    df = df[~df.index.duplicated(keep='first')]
    return df

# --- EXECUÇÃO E TRADUÇÃO ---
dados = baixar_dados_binance('ETH/USDT', '1h', 1825)

print("\nRodando Backtest...")
bt = Backtest(dados, SMA8_24_DayTrade, cash=10000, commission=.0005)
stats = bt.run()

# --- DICIONÁRIO DE TRADUÇÃO (INGLÊS -> PORTUGUÊS) ---
traducao = {
    'Start': 'Início do Teste',
    'End': 'Fim do Teste',
    'Duration': 'Duração Total',
    'Exposure Time [%]': 'Tempo Exposto no Mercado [%]',
    'Equity Final [$]': 'Saldo Final da Conta [$]',
    'Equity Peak [$]': 'Pico Máximo de Capital [$]',
    'Commissions [$]': 'Taxas Pagas (Comissões) [$]',
    'Return [%]': 'Lucro/Prejuízo Total [%]',
    'Buy & Hold Return [%]': 'Retorno se Tivesse só Segurado [%]',
    'Return (Ann.) [%]': 'Retorno Anualizado [%]',
    'Volatility (Ann.) [%]': 'Volatilidade Anual [%]',
    'CAGR [%]': 'Cresc. Anual Composto (CAGR) [%]',
    'Sharpe Ratio': 'Índice Sharpe (Risco/Retorno)',
    'Sortino Ratio': 'Índice Sortino',
    'Calmar Ratio': 'Índice Calmar',
    'Max. Drawdown [%]': 'Queda Máxima (Drawdown) [%]',
    'Avg. Drawdown [%]': 'Queda Média [%]',
    'Max. Drawdown Duration': 'Duração da Pior Queda',
    '# Trades': 'Número Total de Trades',
    'Win Rate [%]': 'Taxa de Acerto [%]',
    'Best Trade [%]': 'Melhor Trade [%]',
    'Worst Trade [%]': 'Pior Trade [%]',
    'Avg. Trade [%]': 'Média de Lucro por Trade [%]',
    'Max. Trade Duration': 'Duração Máxima de um Trade',
    'Avg. Trade Duration': 'Duração Média de um Trade',
    'Profit Factor': 'Fator de Lucro (Profit Factor)',
    'Expectancy [%]': 'Expectativa Matemática [%]',
    'SQN': 'Qualidade do Sistema (SQN)',
    '_strategy': 'Nome da Estratégia'
}


stats_traduzido = stats.rename(index=traducao)


stats_traduzido = stats_traduzido.drop(['_equity_curve', '_trades'], errors='ignore')

print("\n" + "="*50)
print("RELATÓRIO DE PERFORMANCE")
print("="*50)
print(stats_traduzido)
print("="*50)

bt.plot()