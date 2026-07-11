# User Data Isolation

Kullanıcı bazlı ayrım için kayıtlar `user_id` veya `account_id` ile ilişkilendirilir.

Bu aşamada in-memory demo store üzerinde:

- Watchlist kullanıcıya göre filtrelenir.
- Manual portfolio kullanıcıya göre filtrelenir.
- Authenticated endpointler token’daki kullanıcıyı esas alır.

DB modellerinde user/account ilişkileri hazırdır:

- users
- watchlists
- portfolio_positions
- paper_accounts
- paper_orders
- paper_positions
- trade_journal
- backtest_runs
- user_settings

Production’da tüm repository katmanları bu izolasyonu veritabanı seviyesinde zorunlu kılmalıdır.
