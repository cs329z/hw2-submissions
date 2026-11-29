INSERT INTO accounts VALUES (7,'Acme'),(8,NULL),(9,'Beta');
INSERT INTO revisions VALUES
 (10,1,7,'ax',0,NULL),(20,1,8,'AX ',0,NULL),
 (30,1,8,'bx',3,8),(40,1,9,'bx',0,NULL),
 (30,2,8,'bx',3,5),(30,3,NULL,NULL,NULL,NULL);
INSERT INTO tickets VALUES
 (101,8,5,1,NULL),(102,8,5,2,NULL),(103,8,5,1,' AX'),
 (104,8,4,3,'ax');
