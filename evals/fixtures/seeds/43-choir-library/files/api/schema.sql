create table scores(id int primary key, title text not null);
create table score_editions(id int primary key, score_id int not null references scores, publisher text not null, year int, voicing text);
create table score_copies(id int primary key, score_id int not null references scores, edition_id int references score_editions, number int not null);
create table loans(id int primary key, copy_id int not null references score_copies, singer text not null, due date, returned_at date);
