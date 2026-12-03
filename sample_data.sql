-- Online Lottery System (OLS) - demonstration data (safe to run more than once)
-- Logins:  admin@ols.local / Admin@123   alice@example.com / User@1234   bob@example.com / User@1234
USE ols_db;

INSERT IGNORE INTO users (id, full_name, email, phone, password_hash, role) VALUES
(1, 'OLS Administrator', 'admin@ols.local',     NULL,         'pbkdf2:sha256:1000000$2Lh4V3Qj2ifkAZ72$356bc45e46397b5a796dae032b5a478f2b221cc91447950c369337853f505eee', 'admin'),
(2, 'Alice Johnson',     'alice@example.com',   '+15550100001', 'pbkdf2:sha256:1000000$XqSEwNWRBT0SApyV$05397e393e672d04e56e01a030e2b355a940bb24dcfc8594b9b7ead27da03064', 'user'),
(3, 'Bob Smith',         'bob@example.com',     '+15550100002', 'pbkdf2:sha256:1000000$XqSEwNWRBT0SApyV$05397e393e672d04e56e01a030e2b355a940bb24dcfc8594b9b7ead27da03064', 'user');

INSERT IGNORE INTO lottery_draws (id, title, description, ticket_price, numbers_per_ticket, max_number, draw_date, status, created_by) VALUES
(1, 'Weekend Mega Draw',  'Pick 6 numbers from 1-49 for the big weekend jackpot.', 50.00, 6, 49, DATE_ADD(NOW(), INTERVAL 3 DAY),  'open', 1),
(2, 'Daily Lucky 5',      'A quick daily draw: pick 5 numbers from 1-36.',         20.00, 5, 36, DATE_ADD(NOW(), INTERVAL 1 DAY),  'open', 1),
(3, 'Festival Bumper',    'Our biggest prize pool. Pick 6 numbers from 1-49.',    100.00, 6, 49, DATE_ADD(NOW(), INTERVAL 10 DAY), 'open', 1),
(4, 'Last Week Special',  'Completed draw with published results.',                50.00, 6, 49, DATE_SUB(NOW(), INTERVAL 7 DAY),  'completed', 1);

INSERT IGNORE INTO lottery_results (id, draw_id, winning_numbers, published_by) VALUES
(1, 4, '5,12,23,31,40,44', 1);

INSERT IGNORE INTO tickets (id, user_id, draw_id, total_price) VALUES
(1, 2, 4, 50.00),
(2, 2, 4, 50.00),
(3, 3, 4, 50.00),
(4, 3, 4, 50.00),
(5, 2, 1, 50.00);

INSERT IGNORE INTO ticket_numbers (ticket_id, number_value) VALUES
(1,5),(1,12),(1,23),(1,31),(1,40),(1,44),
(2,5),(2,12),(2,23),(2,31),(2,40),(2,45),
(3,5),(3,12),(3,23),(3,8),(3,9),(3,10),
(4,5),(4,12),(4,23),(4,31),(4,1),(4,2),
(5,3),(5,14),(5,22),(5,35),(5,41),(5,48);
