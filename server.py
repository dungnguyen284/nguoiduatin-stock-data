import grpc
from concurrent import futures
import stock_pb2
import stock_pb2_grpc
from vnstock import Vnstock
import pandas as pd
from vnstock.explorer.vci import Company

class StockServiceServicer(stock_pb2_grpc.StockServiceServicer):
    def GetHistoricalData(self, request, context):
        try:
            stock = Vnstock().stock(symbol=request.symbol, source="VCI")
            df = stock.quote.history(start=request.start_date, end=request.end_date, interval="1D")

            records = []
            for _, row in df.iterrows():
                try:
                    record = stock_pb2.HistoricalRecord(
                        date=str(row.get('time', '')),
                        open=float(row.get('open', '')),
                        close=float(row.get('close', '')),
                        high=float(row.get('high', '')),
                        low=float(row.get('low', '')),
                        volume=int(row.get('volume', ''))
                    )
                    records.append(record)
                except (ValueError, TypeError) as e:
                    print(f"Error processing row: {e}")
                    continue
                    
            return stock_pb2.HistoricalDataResponse(records=records)
        except Exception as e:
            print(f"Error in GetHistoricalData: {e}")
            return stock_pb2.HistoricalDataResponse(records=[])

    def GetMajorShareholders(self, request, context):
        company = Vnstock().stock(symbol=request.symbol, source='VCI').company
        shareholders = company.shareholders().head(10)

        records = []
        for _, row in shareholders.iterrows():
            records.append(stock_pb2.Shareholder(
                name = str(row.get("share_holder", "")),
                quantity = int(row.get("quantity", "")),
                ownership_percentage = float(row.get("share_own_percent", "")),
                update_date = str(row.get("update_date", "")),
            ))
        return stock_pb2.MajorShareholdersResponse(shareholders=records)

    def GetNews(self, request, context):
        company = Vnstock().stock(symbol=request.symbol, source='VCI').company
        news = company.news().head(5)

        records = []
        for _, row in news.iterrows():
            records.append(stock_pb2.NewsArticle(
                title = str(row.get("news_title", "")),
                published_date = str(row.get("public_date", "")),
                url = str(row.get("news_source_link", "")),
                summary = str(row.get("news_full_content", "")),
            ))
        return stock_pb2.NewsResponse(articles=records)

    def GetEvents(self, request, context):
        try:
            company = Vnstock().stock(symbol=request.symbol, source='VCI').company
            events = company.events()
            
            # Sort events by public_date in descending order
            events = events.sort_values(by='public_date', ascending=False).head(5)

            records = []
            for _, row in events.iterrows():
                records.append(stock_pb2.Event(
                    event_title=str(row.get("event_title", "")),
                    public_date=str(row.get("public_date", "")),
                    issue_date=str(row.get("issue_date", "")),
                    source_url=str(row.get("source_url", "")),
                    event_list_code=str(row.get("event_list_code", "")),
                    ratio=str(row.get("ratio", "")),
                    value=str(row.get("value", "")),
                    record_date=str(row.get("record_date", "")),
                    exright_date=str(row.get("exright_date", "")),
                    event_list_name=str(row.get("event_list_name", ""))
                ))
            return stock_pb2.EventsResponse(events=records)
        except Exception as e:
            print(f"Error in GetEvents: {e}")
            return stock_pb2.EventsResponse(events=[])

    def GetOfficers(self, request, context):
        try:
            company = Vnstock().stock(symbol=request.symbol, source='VCI').company
            officers = company.officers(filter_by='working').head()

            records = []
            for _, row in officers.iterrows():
                records.append(stock_pb2.Officer(
                    officer_name=str(row.get("officer_name", "")),
                    officer_position=str(row.get("officer_position", "")),
                    position_short_name=str(row.get("position_short_name", "")),
                    update_date=str(row.get("update_date", "")),
                    officer_own_percent=float(row.get("officer_own_percent", 0)),
                    quantity=int(row.get("quantity", 0))
                ))
            return stock_pb2.OfficersResponse(officers=records)
        except Exception as e:
            print(f"Error in GetOfficers: {e}")
            return stock_pb2.OfficersResponse(officers=[])

    def GetTradingStats(self, request, context):
        try:
            company = Company(request.symbol)
            quote = company.trading_stats()

            stats = stock_pb2.TradingStats(
                ceiling=float(quote.get('ceiling', 0)),
                floor=float(quote.get('floor', 0)),
                ref_price=float(quote.get('ref_price', 0)),
                open=float(quote.get('open', 0)),
                match_price=float(quote.get('match_price', 0)),
                close_price=float(quote.get('close_price', 0)),
                price_change=float(quote.get('price_change', 0))
            )
            return stock_pb2.TradingStatsResponse(stats=stats)
        except Exception as e:
            print(f"Error in GetTradingStats: {e}")
            return stock_pb2.TradingStatsResponse(stats=stock_pb2.TradingStats())

    def GetIncomeStatement(self, request, context):
        try:
            stock = Vnstock().stock(symbol=request.symbol, source='VCI')
            df = stock.finance.income_statement(period=request.period, lang='en', dropna=True).head()

            records = []
            for _, row in df.iterrows():
                try:
                    record = stock_pb2.IncomeStatementRecord(
                        year=int(row.get('yearReport', '')),
                        quarter=int(row.get('lengthReport', 0)),
                        revenue=float(row.get('Revenue (Bn. VND)', 0)),
                        net_profit=float(row.get('Profit before tax', 0)),
                        profit_after_tax=float(row.get('Net Profit For the Year', 0)),
                        profit_attributable_to_parent=float(row.get('Attributable to parent company', 0))
                    )
                    records.append(record)
                except (ValueError, TypeError) as e:
                    print(f"Error processing row: {e}")
                    continue

            return stock_pb2.IncomeStatementResponse(records=records)
        except Exception as e:
            print(f"Error in GetIncomeStatement: {e}")
            return stock_pb2.IncomeStatementResponse(records=[])

    def GetFinanceRatios(self, request, context):
        try:
            stock = Vnstock().stock(symbol=request.symbol, source='VCI')
            df = stock.finance.ratio(period=request.period, lang='en', dropna=True).head()
            
            records = []
            for _, row in df.iterrows():
                try:
                    # Extract year and quarter based on period
                    if request.period == 'year':
                        year = int(row[('Meta', 'yearReport')])
                        quarter = 0  # For yearly data, quarter is not applicable
                    else:
                        year = int(row[('Meta', 'yearReport')])
                        quarter = int(row[('Meta', 'lengthReport')])

                    # Get values with safe fallback
                    def get_value(category, metric, default=0.0):
                        try:
                            return float(row[(category, metric)])
                        except (KeyError, ValueError, TypeError):
                            return default

                    record = stock_pb2.FinanceRatiosRecord(
                        year=year,
                        quarter=quarter,
                        debt_to_equity=get_value('Chỉ tiêu cơ cấu nguồn vốn', 'Debt/Equity'),
                        fixed_asset_to_equity=get_value('Chỉ tiêu cơ cấu nguồn vốn', 'Fixed Asset-To-Equity'),
                        equity_to_charter_capital=get_value('Chỉ tiêu cơ cấu nguồn vốn', "Owners' Equity/Charter Capital"),
                        net_profit_margin=get_value('Chỉ tiêu khả năng sinh lợi', 'Net Profit Margin (%)'),
                        roe=get_value('Chỉ tiêu khả năng sinh lợi', 'ROE (%)'),
                        roic=get_value('Chỉ tiêu khả năng sinh lợi', 'ROIC (%)'),
                        roa=get_value('Chỉ tiêu khả năng sinh lợi', 'ROA (%)'),
                        dividend_yield=get_value('Chỉ tiêu khả năng sinh lợi', 'Dividend yield (%)'),
                        financial_leverage=get_value('Chỉ tiêu thanh khoản', 'Financial Leverage'),
                        market_capital=get_value('Chỉ tiêu định giá', 'Market Capital (Bn. VND)'),
                        outstanding_shares=get_value('Chỉ tiêu định giá', 'Outstanding Share (Mil. Shares)'),
                        pe_ratio=get_value('Chỉ tiêu định giá', 'P/E'),
                        pb_ratio=get_value('Chỉ tiêu định giá', 'P/B'),
                        ps_ratio=get_value('Chỉ tiêu định giá', 'P/S'),
                        p_cash_flow=get_value('Chỉ tiêu định giá', 'P/Cash Flow'),
                        eps=get_value('Chỉ tiêu định giá', 'EPS (VND)'),
                        bvps=get_value('Chỉ tiêu định giá', 'BVPS (VND)')
                    )
                    records.append(record)
                except Exception as e:
                    print(f"Error processing row: {e}")
                    continue

            return stock_pb2.FinanceRatiosResponse(records=records)
        except Exception as e:
            print(f"Error in GetFinanceRatios: {e}")
            import traceback
            print(traceback.format_exc())
            return stock_pb2.FinanceRatiosResponse(records=[])

    def GetPriceBoard(self, request, context):
        try:
            # Convert protobuf RepeatedScalarContainer to Python list
            symbols_list = list(request.symbols)
            if not symbols_list:
                return stock_pb2.PriceBoardResponse(records=[])

            stock = Vnstock().stock(symbol=symbols_list[0], source='VCI')
            df = stock.trading.price_board(symbols_list)
            
            records = []
            for _, row in df.iterrows():
                try:
                    record = stock_pb2.PriceBoardRecord(
                        symbol=str(row[('listing', 'symbol')]),
                        ceiling=float(row[('listing', 'ceiling')]),
                        floor=float(row[('listing', 'floor')]),
                        ref_price=float(row[('listing', 'ref_price')]),
                        stock_type=str(row[('listing', 'stock_type')]),
                        exchange=str(row[('listing', 'exchange')]),
                        trading_status=str(row[('listing', 'trading_status')]),
                        security_status=str(row[('listing', 'security_status')]),
                        last_trading_date=str(row[('listing', 'last_trading_date')]) if pd.notna(row[('listing', 'last_trading_date')]) else "",
                        listed_share=int(row[('listing', 'listed_share')]),
                        sending_time=str(row[('listing', 'sending_time')]),
                        organ_name=str(row[('listing', 'organ_name')]),
                        mapping_symbol=str(row[('listing', 'mapping_symbol')]) if pd.notna(row[('listing', 'mapping_symbol')]) else "",
                        product_grp_id=str(row[('listing', 'product_grp_id')]),
                        partition=int(row[('listing', 'partition')]),
                        trading_date=str(row[('listing', 'trading_date')]),
                        accumulated_value=float(row[('match', 'accumulated_value')]),
                        accumulated_volume=int(row[('match', 'accumulated_volume')]),
                        avg_match_price=float(row[('match', 'avg_match_price')]),
                        current_room=int(row[('match', 'current_room')]),
                        foreign_buy_volume=int(row[('match', 'foreign_buy_volume')]),
                        foreign_sell_volume=int(row[('match', 'foreign_sell_volume')]),
                        foreign_buy_value=float(row[('match', 'foreign_buy_value')]),
                        foreign_sell_value=float(row[('match', 'foreign_sell_value')]),
                        highest=float(row[('match', 'highest')]),
                        lowest=float(row[('match', 'lowest')]),
                        match_price=float(row[('match', 'match_price')]),
                        match_type=str(row[('match', 'match_type')]),
                        match_vol=int(row[('match', 'match_vol')]),
                        total_room=int(row[('match', 'total_room')]),
                        total_buy_orders=int(row[('match', 'total_buy_orders')]),
                        total_sell_orders=int(row[('match', 'total_sell_orders')]),
                        bid_count=int(row[('match', 'bid_count')]),
                        ask_count=int(row[('match', 'ask_count')]),
                        reference_price=float(row[('match', 'reference_price')]),
                        bid_1_price=float(row[('bid_ask', 'bid_1_price')]),
                        bid_1_volume=int(row[('bid_ask', 'bid_1_volume')]),
                        bid_2_price=float(row[('bid_ask', 'bid_2_price')]),
                        bid_2_volume=int(row[('bid_ask', 'bid_2_volume')]),
                        bid_3_price=float(row[('bid_ask', 'bid_3_price')]),
                        bid_3_volume=int(row[('bid_ask', 'bid_3_volume')]),
                        ask_1_price=float(row[('bid_ask', 'ask_1_price')]),
                        ask_1_volume=int(row[('bid_ask', 'ask_1_volume')]),
                        ask_2_price=float(row[('bid_ask', 'ask_2_price')]),
                        ask_2_volume=int(row[('bid_ask', 'ask_2_volume')]),
                        ask_3_price=float(row[('bid_ask', 'ask_3_price')]),
                        ask_3_volume=int(row[('bid_ask', 'ask_3_volume')])
                    )
                    records.append(record)
                except Exception as e:
                    print(f"Error processing row: {e}")
                    continue

            return stock_pb2.PriceBoardResponse(records=records)
        except Exception as e:
            print(f"Error in GetPriceBoard: {e}")
            import traceback
            print(traceback.format_exc())
            return stock_pb2.PriceBoardResponse(records=[])

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    stock_pb2_grpc.add_StockServiceServicer_to_server(StockServiceServicer(), server)
    server.add_insecure_port('[::]:50051')
    print("✅ Server started at port 50051")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()