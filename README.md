# Financial ReAct Agent

Financny asistent postaveny na LangChain ReAct frameworku s Claude API (Anthropic).

Agent pouziva ReAct (Reasoning + Acting) pattern - sam sa rozhodne ktory nastroj pouzit podla otazky:
- **Wikipedia** - definicie pojmov (ETF, P/E ratio, CAGR...)
- **WebSearch** - aktualne spravy a ceny (DuckDuckGo)
- **Calculator** - financne vypocty (ROI, CAGR, % zmena)
- **Portfolio DB** - lokalna CSV databaza portfolia

## Instalacia

```bash
pip install -r requirements.txt

cp .env.example .env
# otvor .env a doplnit ANTHROPIC_API_KEY z https://console.anthropic.com/
```

## Spustenie

```bash
# interaktivny chat (vyzaduje API kluc)
python agent.py

# demo mod - otestuje lokalne nastroje bez API kluca
python agent.py --demo
```

## Priklady otazok

| Otazka | Nastroj |
|--------|---------|
| Co je to ETF fond? | Wikipedia |
| Najdi aktualne spravy o Nvidii | WebSearch |
| Vypocitaj ROI ak som kupil za 10000 a predal za 14500 | Calculator |
| Ukaz mi cele portfolio | Portfolio DB |
| Suhrn portfolia | Portfolio DB |
| CAGR z 5000 na 18000 za 7 rokov | Calculator |

## Kalkulacka - formaty vstupov

```
roi:buy=10000,sell=15000
cagr:start=1000,end=3000,years=5
pct_change:old=380,new=495
1000 * 1.07 ** 20
```

## Struktura projektu

```
financial-agent/
├── agent.py               # hlavny ReAct agent + chat loop
├── tools/
│   └── financial_tools.py # calculator + portfolio nastroje
├── data/
│   └── portfolio.csv      # lokalna "databaza" portfolia
├── .env.example
├── requirements.txt
└── README.md
```

## Technologie

- LangChain 0.3.x - ReAct agent framework
- Claude Sonnet (Anthropic) - LLM
- Wikipedia API - znalostna baza
- DuckDuckGo Search - aktualne info z internetu
- Pandas - spracovanie CSV dat
