create table organizations(id text primary key);
create table users(id text primary key);
create table memberships(org text references organizations, actor text references users, role text not null, primary key(org,actor));
create table audit(id text primary key,org text,actor text,action text,resource text,ts double precision);
insert into organizations values ('demo');
insert into users values ('viewer'),('analyst'),('engineer'),('admin');
insert into memberships select 'demo', id, id from users;
