$uri = "mongodb://127.0.0.1:27017"
mongoimport --uri $uri --db edudata_demo --collection etudiants --drop --file .\etudiants.documents.json --jsonArray
mongoimport --uri $uri --db edudata_demo --collection evenements_lms --drop --file .\evenements_lms.documents.json --jsonArray
