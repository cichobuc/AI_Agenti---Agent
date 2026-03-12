# Financial ReAct Agent - LangChain + Claude API
# Domaca uloha - financny asistent s nastromi
# pouziva ReAct pattern na rozhodovanie ktory tool pouzit

import os
import sys
from dotenv import load_dotenv

load_dotenv()

from langchain_anthropic import ChatAnthropic
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools import Tool
from langchain_community.tools import WikipediaQueryRun, DuckDuckGoSearchRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain.prompts import PromptTemplate

sys.path.insert(0, os.path.dirname(__file__))
from tools.financial_tools import calculate_finance, get_portfolio


# nastavi LLM model - pouzivam claude sonnet
def get_llm():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key == "sk-ant-your-key-here":
        print("CHYBA: Nemas nastaveny ANTHROPIC_API_KEY!")
        print("Skopiruj .env.example ako .env a doplni kluc")
        print("Kluc ziskas na: https://console.anthropic.com/")
        sys.exit(1)

    llm = ChatAnthropic(
        model="claude-sonnet-4-5",
        anthropic_api_key=api_key,
        temperature=0,
        max_tokens=2048,
    )
    return llm


# vytvori vsetky nastroje ktore agent pouziva
def build_tools():
    # wikipedia - na hladanie definicii a vysvetleni
    wiki = WikipediaQueryRun(
        api_wrapper=WikipediaAPIWrapper(
            lang="en",
            top_k_results=2,
            doc_content_chars_max=1500,
        )
    )
    wiki_tool = Tool(
        name="Wikipedia",
        func=wiki.run,
        description="Vyhladaj definicie a vysvetlenia financnych pojmov, firiem alebo ekonomickych konceptov na Wikipedii. "
                    "Pouzi pre: 'co je ETF', 'co je P/E ratio', 'historia Bitcoinu'.",
    )

    # duckduckgo - na aktualne spravy
    ddg_tool = Tool(
        name="WebSearch",
        func=DuckDuckGoSearchRun().run,
        description="Vyhladaj aktualne spravy, ceny a novinky na internete. "
                    "Pouzi pre otazky o aktualnom diani alebo trhovych cenach. "
                    "Priklady: 'aktualna cena NVDA', 'spravy o Nvidii'.",
    )

    return [wiki_tool, ddg_tool, calculate_finance, get_portfolio]


# ReAct prompt - podla dokumentacie langchain
# https://python.langchain.com/docs/modules/agents/
REACT_PROMPT = PromptTemplate.from_template(
    "Si financny asistent. Pomozes s investiciami, vypoctami a analyzou portfolia. "
    "Odpovedaj v slovencine (okrem technickych terminov).\n\n"
    "Mas k dispozicii tieto nastroje:\n"
    "{tools}\n\n"
    "Pouzi VYHRADNE tento format:\n\n"
    "Question: vstupna otazka\n"
    "Thought: co si myslim a co urobim\n"
    "Action: [presny nazov nastroja z: {tool_names}]\n"
    "Action Input: vstup pre nastroj\n"
    "Observation: vysledok nastroja\n"
    "... (mozes opakovat Thought/Action/Action Input/Observation)\n"
    "Thought: Teraz poznam konecnu odpoved\n"
    "Final Answer: zaverecna odpoved pre pouzivatela\n\n"
    "DOLEZITE:\n"
    "- Action musi byt JEDEN z: {tool_names}\n"
    "- Nikdy nevynechaj 'Thought:' pred 'Action:'\n"
    "- Final Answer pis az ked mas vsetky potrebne informacie\n\n"
    "Begin!\n\n"
    "Question: {input}\n"
    "Thought:{agent_scratchpad}"
)


def build_agent():
    llm = get_llm()
    tools = build_tools()

    agent = create_react_agent(llm=llm, tools=tools, prompt=REACT_PROMPT)

    # max_iterations=8 aby sa nezacyklil
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,           # zobrazi kroky agenta
        max_iterations=8,
        handle_parsing_errors=True,
        return_intermediate_steps=False,
    )
    return executor


# hlavny chat loop
def run_interactive():
    print("\n" + "=" * 50)
    print("  Financial ReAct Agent - Claude API")
    print("  Nastroje: Wikipedia | WebSearch | Calculator | Portfolio")
    print("=" * 50)
    print("\nPriklady otazok:")
    print("  - Co je to ETF fond?")
    print("  - Vypocitaj ROI ak som kupil za 10000 a predal za 14500")
    print("  - Ukaz mi moje cele portfolio")
    print("  - Aky je suhrn mojho portfolia?")
    print("  - Ktore akcie mi idu najlepsie?")
    print("  - CAGR z 5000 na 18000 za 7 rokov")
    print("  - Najdi aktualne spravy o Nvidii")
    print("\nNapis 'exit' pre ukoncenie.\n")

    agent = build_agent()

    while True:
        try:
            user_input = input("Ty: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nDovidenia!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "koniec", "q"):
            print("Dovidenia!")
            break

        print()
        try:
            result = agent.invoke({"input": user_input})
            print(f"\nAgent: {result['output']}")
        except Exception as e:
            print(f"\nChyba: {e}")
        print("-" * 50)


# demo mod - na testovanie bez API kluca
def run_demo():
    print("\nDEMO MOD - testovanie lokalnych nastrojov (bez API kluca)\n")
    print("=" * 50)

    # otestujeme vsetky funkcie
    print("\n[Portfolio - cele]")
    print(get_portfolio.invoke("all"))

    print("\n[Portfolio - suhrn]")
    print(get_portfolio.invoke("summary"))

    print("\n[Portfolio - najlepsie]")
    print(get_portfolio.invoke("best"))

    print("\n[Portfolio - najhorsie]")
    print(get_portfolio.invoke("worst"))

    print("\n[Portfolio - detail AAPL]")
    print(get_portfolio.invoke("AAPL"))

    print("\n[Portfolio - sektor Technology]")
    print(get_portfolio.invoke("Technology"))

    print("\n[Vypocet ROI]")
    print(calculate_finance.invoke("roi:buy=10000,sell=14500"))

    print("\n[Vypocet CAGR]")
    print(calculate_finance.invoke("cagr:start=5000,end=18000,years=7"))

    print("\n[Percentualna zmena]")
    print(calculate_finance.invoke("pct_change:old=380,new=495"))

    print("\n[Math: 1000 * 1.07^20]")
    print(calculate_finance.invoke("1000 * 1.07 ** 20"))

    print("\n" + "=" * 50)
    print("Vsetky lokalne nastroje funguju!")
    print("Pre plneho agenta nastav ANTHROPIC_API_KEY v .env")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        run_demo()
    else:
        run_interactive()
