create table reviews(id text primary key, org text references organizations, job text references jobs, line text, actor text, disposition text, recorded double precision);
