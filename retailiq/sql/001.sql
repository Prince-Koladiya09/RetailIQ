create table jobs(id text primary key,org text references organizations,actor text,token text,task text,args text,state text,created double precision,lease double precision,attempt integer,result text,unique(org,token));
create index queue on jobs(state,created);
create index history on jobs(org,task,created);
