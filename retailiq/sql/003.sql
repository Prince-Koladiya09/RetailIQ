create table aliases(org text,task text,snapshot text,current_id text references jobs,previous_id text references jobs,primary key(org,task,snapshot));
