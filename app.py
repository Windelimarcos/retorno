import streamlit as st
import pandas as pd
import calculator

st.set_page_config(page_title="Investment Calculator (Simulador de Renda Variável)", layout="wide")

st.title("💰 Simulador de Investimento com Reinvestimento de Dividendos")
st.markdown("""
Esta ferramenta simula o crescimento do seu patrimônio em Ações e FIIs brasileiros, considerando que todos os dividendos recebidos foram reinvestidos automaticamente no mesmo ativo.
""")

# Sidebar inputs
st.sidebar.header("Parâmetros")

ticker = st.sidebar.text_input("Ticker do Ativo (ex: ITUB4, PETR4, HGLG11, IBOV)", value="ITUB4").upper()
initial_amount = st.sidebar.number_input("Investimento Inicial (R$)", value=1000.0, min_value=100.0)
start_date = st.sidebar.date_input("Data de Início", value=pd.to_datetime("2010-01-01"))

if st.sidebar.button("Calcular"):
    with st.spinner(f"Buscando dados para {ticker}..."):
        try:
            summary, df = calculator.calculate_return(ticker, initial_amount, start_date)
            
            if summary is None:
                st.error("Não foi possível encontrar dados para este ativo nesta data.")
            else:
                # Top metrics
                col1, col2, col3 = st.columns(3)
                
                final_val = summary['Final Balance']
                initial = summary['Initial Investment']
                return_pct = summary['Total Return %']
                val_no_reinvest = summary['Value Without Reinvestment']
                
                col1.metric("Saldo Final (Com Reinvestimento)", f"R$ {final_val:,.2f}", f"{return_pct:,.2f}%")
                col2.metric("Saldo Final (Sem Reinvestimento)", f"R$ {val_no_reinvest:,.2f}", f"{(val_no_reinvest - initial)/initial*100:,.2f}%")
                col3.metric("Dividendos Totais Reinvestidos", f"R$ {summary['Total Dividends Reinvested']:,.2f}")
                
                # Chart
                st.subheader("Evolução do Patrimônio")
                
                chart_data = df[['Portfolio_Value', 'Value_No_Reinvest']].rename(columns={
                    'Portfolio_Value': 'Com Reinvestimento',
                    'Value_No_Reinvest': 'Sem Reinvestimento (Apenas Cotação)'
                })
                
                st.line_chart(chart_data)
                
                # Data Table
                with st.expander("Ver dados detalhados"):
                    st.dataframe(df.sort_index(ascending=False))
                    
        except Exception as e:
            st.error(f"Ocorreu um erro: {str(e)}")
            st.write("Verifique se o ticker está correto e se há dados disponíveis para a data selecionada.")

st.markdown("---")
st.caption("Dados fornecidos pelo Yahoo Finance via biblioteca `yfinance`. Os valores são aproximações e podem apresentar divergências devido a ajustes de base, splits complexos ou dados faltantes.")
