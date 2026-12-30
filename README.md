# BREW ADS server
Researching and (re)building a Qualcomm BREW ADS/BDS server.

# What all this is:
BREW (**B**inary **R**untime **E**nvironment for **W**ireless devices) is an application runtime platform mainly used on CDMA phones (and a few GSM/UMTS phones with a Qualcomm SoC). It was a competitor to J2ME.

ADS (**A**pplication **D**ownload **S**erver) is the server the phone connects to via some sort of app store on the phone to download BREW apps and content. Once the BDS (see info below) loads all the info and catalog and someone clicks on something to download, the ADS will handle that download.

BDS (**B**REW **D**istribution **S**ystem) is a management system in the ADS that handles app distribution, catalog, payment and billing system (for paid content), basically the handler for apps before downloading. 

On surface level, someone opens the BREW store (let's say a Verizon phone with Get It Now for example) --> catalog loads and shows all apps and content --> apps can be selected and downloaded. What's going on behind the scenes is when Get It Now is opened, the phone connects to the ADS server (Verizon's was apps.myvzw.com) --> BDS loads content --> when something is selected, ADS will distribute that and start the download.

Carriers had their own ADS server URLs, such as:
* apps.myvzw.com/apps2.myvzw.com (Verizon)
* testapps.vzwtest.com/testapps.myvzw.com (Verizon test ADS)
* brew.ntelos.com (nTelos)
* brewuione.uscc.net (US Cellular)
* brewdownload.alltel.net (Alltel)
* ads.sprint.net (Sprint)
* leap-prod-vip.qualcomm.com (Cricket/Leap Wireless)
* leap-test-vip.qualcomm.com (Cricket/Leap Wireless test ADS)
* brew.metropcs.net (MetroPCS)

All of them seemingly do the same tasks.

### If only it were that simple...
This is BREW, of course you can't just access the server and get the content! How it *ACTUALLY* works in depth is the phone sends data and an authentication to the ADS server, the server checks and accepts that, the phone then sends a request to get the category content, and then in those categories is finally where the app is. This is simplified though, I'll explain in detail later below.

But that's not it yet, there's also handing out .MIF files for apps which is where the BDS comes in. BREW apps have a .MOD, a .SIG, misc app data (like .BAR), and a .MIF. MIFs contain the application data like the app name and icon. On older BREW versions, these MIF files are encrypted and tied to the phone's ESN, so it can't just sit there waiting to be downloaded. On ALL BREW versions, the .SIG is also important as it contains the app's signature, along with an expiration date, any certificates, and of course the phone's ESN. The BDS distributes these files to each phone when reading the data it was sent from the phone.

# Going in-depth of a BREW ADS
I decided to see what *exactly* was happening. LG CDMA phones are able to change the BREW ADS server URL, so I took advantage of that and changed the now dead URLs to my own server URL. I then saw the error codes on the phone changed as I was messing around with the URLs. I'm not exactly sure what they mean, but this is what they are to my best understanding:
* 33/32 - Cannot connect to server (original one, appears when using the dead apps.myvzw.com URL)
  * Some phones say 3332, grouped together? I'm guessing 33 is when trying the first URL and 32 is when trying the alternative URL, both fail.
* 1288/1281 - Cannot find hostname (when URL is typed incorrectly. I don't know why there's 2 codes)
* 27 - Can reach server, but there's no content to fetch or display (the one I'm stuck on when using my own server. It can reach the server, but there's nothing in the server it can get)

On the phone's traffic, I saw it was trying to make a GET request to some file called "AppFac" in a /servlet folder, so I created a blank one to test.
(AppFac is a crucial file... keep this name in mind)
```
13:29:24.277475 IP 10.55.0.2.47783 > http://dg599.com.80: Flags [S], seq 2529325056, win 16384, options [mss 1460,wscale 0,eol], length 0
13:29:24.290319 IP http://dg599.com.80 > 10.55.0.2.47783: Flags [S.], seq 944835966, ack 2529325057, win 65535, options [mss 1460,nop,wscale 8], length 0
13:29:24.557529 IP 10.55.0.2.47783 > http://dg599.com.80: Flags [.], ack 1, win 16384, length 0
13:29:24.997407 IP 10.55.0.2.47783 > http://dg599.com.80: Flags [P.], seq 1:408, ack 1, win 16384, length 407: HTTP: GET /servlet/AppFac?action=userAuth HTTP/1.1
13:29:25.011103 IP http://dg599.com.80 > 10.55.0.2.47783: Flags [P.], seq 1:270, ack 408, win 254, length 269: HTTP: HTTP/1.1 200 OK
```
What this log shows is the phone reaches my server (dg599.com) and gets the AppFac file in the /servlet folder, but it uses an action for authentication (the `?action=userAuth` string at the end of the URL). On the phone's settings, there's a section for authentication and its (unfortunately hardcoded) option was SID. What it looked like it was doing was trying to use AppFac as some sort of handler to authenticate the phone via its SID.

After setting up server-side logs, here's what it showed:
```
Cookie: AUTHSCHEME=1;
MIN=310005555555555;
API=5.0.3.1;
PLATFORM=1420;
LANGUAGE=en;
CARRIER=200;
RAND=3175755592;
TIME=1480010894;
SID=310005555555555;
HASH=030F78E5845D52DB1BE21020B496C4C2
```
Now this matched up with the phone's settings. SID is sent, MIN and SID are just the phone's IMSI (31000 + phone number, in this case being 555-555-5555). API is BREW version, language is the phone's preferred set language, carrier ID (200 is Verizon's. Don't know why it's there but a theory is the ADS URLs are just a proxy to reach a central Qualcomm ADS, and the carrier ID is used to determine which apps or specific carrier content to load?). A timestamp is also sent. RAND and HASH seem to be encrypted data. Findings matching up with [an old thread about messing with Get It Now on HowardForums](https://www.howardforums.com/threads/messing-w-getitnow.664273/).

A useragent was also logged:
```
User-Agent: BREW-Applet/0x01010EA7
 (BREW/01.00.04.608; DeviceId: 1420; Lang: en)
 ```
 It doesn't seem to have any use for an ADS though.

 # Now the main problem... AppFac
 All phones attempt to grab AppFac and use it as a handler. On Verizon phones, it's currently not possible to get past the authentication its requesting. 

(Some phones such as the LG EnV2 request CertFac instead of AppFac, but since majority of phones request AppFac, that will be the testing file instead of CertFac for now). 

However on an nTelos phone, it skips auth and goes right to the action that grabs categories (`?action=getCategoryList`) which allowed better logs on the custom server, along with no error code on the phone (says "Sorry, no items found" instead).
 Interestingly, it first requests a file called **ads.txt** in a /ads folder. Creating a blank one on the server seemed to make it go to the next step using AppFac.
 ```
 2026-12-29 13:00:15.337939 /ads/ads.txt
  Host: dg599.com
  User-Agent: BREW-Applet/0x01001000 (BREW/3.1.5.145; DeviceId:  1350; Lang: en)
  Connection: Keep-Alive
  Cookie: AUTHSCHEME=1;MIN=310005555555555;API=3.1.5.145;PLATFORM=1350;LANGUAGE=en;CARRIER=87;RAND=31922038;TIME=1482602370;SID=310005555555555;HASH=31F9A796917F57B86242F9877C260513
  X-BREWACCEPT: application/vnd.qualcomm.qis.pkg, application/vnd.qualcomm.brew.app.res, application/vnd.qualcomm.brew.app, application/vnd.qualcomm.brew.firmware

2026-12-29 13:00:16.496730 /servlet/AppFac?action=getCategoryList
  Host: dg599.com
  User-Agent: BREW-Applet/0x01001000 (BREW/3.1.5.145; DeviceId:  1350; Lang: en)
  Connection: Keep-Alive
  Cookie: AUTHSCHEME=1;MIN=310005555555555;API=3.1.5.145;PLATFORM=1350;LANGUAGE=en;CARRIER=87;RAND=1318499655;TIME=1482602378;SID=310005555555555;HASH=C4A4060B02D4AF6C7E138047395B2E91
  X-BREWACCEPT: application/vnd.qualcomm.qis.pkg, application/vnd.qualcomm.brew.app.res, application/vnd.qualcomm.brew.app, application/vnd.qualcomm.brew.firmware
  ```
(87 is nTelos's carrier ID)

What it was doing is check for ads.txt, see it's there, then use AppFac to get the category list. It's not requesting it in a common format like plain text or XML/JSON or anything like that, it's trying to use BREW-specific MIME types (accepts "application" in specific Qualcomm pkg/res/firmware file types). With the help of Claude **(disclaimer - AI assistance was used in some parts of this research)**, a python script was created that acted as a relay and handled the `getCategoryList` action by trying requests and MIME headers the phone may want. It would also create a dummy **getCategoryList.txt** file containing possible headers the phone may recognize... to no success. 

After going through some phone's firmware files and EFS (Embedded File System), there were a few files and strings that helped. One useful file was "persistence.db" which contained cached data of a list of BREW apps in the BREW app store on the phone. This discovery revealed that getCategoryList wasn't in plain text, but rather in a structured binary TLV format. Another python script by Claude restructured the getCategoryList.txt file to the binary data. It would still fail, meaning the structure must be either requesting it in a specific format or using encryption.

Other files in the EFS such as mShop.bar (short for Moticom Shop -- a Qualcomm brand) revealed more actions using AppFac: categoryId, categoryName, itemID, itemName; plus event names CatalogActor_CategoryFound, categoryNotFound, itemNotFound. These are useful for documentation but not helpful for getting past userAuth or getCategoryList.
