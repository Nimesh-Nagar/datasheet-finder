CLAUDE Guides

**Step 2: API keys and a config class** 
You'll get keys for both distributors, test them by hand with curl, then write your first class, which loads the keys into the app. Calling the APIs with curl first shows you exactly what goes over the wire, so you'll know what your Python code must do in Step 4.

**2a. DigiKey: OAuth2 "client credentials"**
**2b. Mouser: plain API key**

**Step 3: Data model and your first adapter**
You'll create three files. I give you the outline and the rules, and you write the bodies.

3a. app/models.py: what a result looks like
3b. app/sources/base.py: the contract every source must follow (abstraction)
3c. app/sources/digikey.py: inheritance and encapsulation

