import json
class Database:

     def insert(self,name,email,password):
         with open("user.json","r") as f:
             users=json.load(f)

             if email in users:
                 return 0
             else:
                 users[email]=[name,password]
         with open("user.json","w") as f:
                json.dump(users,f,indent=4)
                return 1
     def search(self,email,password):
         with open("user.json","r") as f:
             users=json.load(f)
             if email in users:
                 if users[email][1]==password:
                  return 1
                 else:
                     return 0
             else:
                 return 0
