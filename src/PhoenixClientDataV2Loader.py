import json
from datetime import datetime

import requests

from model.PhoenixClient import PhoenixClient
from util.PhoenixUtil import PhoenixUtil


class PhoenixClientDataV2Loader:

    # functions
    # connectAndRetrieve
    # readProfileData - parse the client profile
    # getProfileDetails = goes through the list of captured userIds available today and then calls readProfileData to
    #   parse the client profile page

    def __init__(self, property_manager, i_persistence, isServiceMode):
        self.property_manager = property_manager
        self.i_persistence = i_persistence
        self.isServiceMode = isServiceMode

    def connect_and_retrieve(self, relativeUri):
        url = self.property_manager.getApiProviderUrl() + relativeUri
        with open(self.property_manager.getApiHeadersJsonPath()) as api_headers:
            headers = json.load(api_headers)
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            print(f"[ERROR] : Status code : {response.status_code} . Description : {response.text} Url : {url}")
            return None
        # This can cause an error. Therefore handle it better
        return response.json()

    def read_profile_data(self, user_id) -> PhoenixClient:
        debug = False
        client = PhoenixClient()
        telephone = self.read_telephone_number(user_id)
        email = self.read_email(user_id)
        rates = self.read_rates(user_id)
        stats = self.read_profile(user_id)
        if debug:
            print("User ID : " + user_id)
            print(f"Telephone : {telephone}")
            print(f"Email : {email}")
            print(f"rates : {rates}")
            print(f"stats : {stats}")

        # for the console as information
        username = stats["nickname"]
        userId = stats["userId"]
        print(f"[INFO] {username} ({userId})")

        # now populate the required data into the dto
        client.telephone = telephone
        client.email = email
        client.userId = stats["userId"]  # to be populated
        client.urlPage = ""  # to be populated
        client.userName = stats["nickname"]
        client.memberSince = stats["registeredDate"]  # check if this needs to be formatted
        client.ethnicity = stats["ethnicity"]
        if stats["hairColour"] is not None:
            client.hairColour = stats["hairColour"] + (stats["hairLength"] or "")
        else:
            client.hairColour = None
        # client.hairColour = stats["hairColour"] + " " + stats["hairLength"]
        client.eyeColour = stats["eyeColour"]
        client.dressSize = stats["dressSize"]
        client.age = PhoenixUtil.checkJsonNodeAndReturnValue(stats["age"], "integer")
        client.rating = stats["ratings"]
        client.nationality = stats["nationality"]
        if stats["height"] is not None:
            client.height = PhoenixUtil.convertHeight(stats["height"])  # check if we need to convert it here
        client.verified = stats["verified"]
        client.region = PhoenixUtil.checkJsonNodeAndReturnValue(stats["region"], "text")
        client.location = PhoenixUtil.checkJsonNodeAndReturnValue(stats["town"], "text")
        client.preferenceList = stats["preferences"]
        client.refreshTime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        client.urlPage = self.property_manager.getProviderUrl() + f"/viewProfile.asp?userID={user_id}"
        rate15Min = PhoenixUtil.checkJsonNodeAndReturnValue(rates[7], "integer")
        rate30Min = PhoenixUtil.checkJsonNodeAndReturnValue(rates[1], "integer")
        rate45Min = PhoenixUtil.checkJsonNodeAndReturnValue(rates[9], "integer")
        rate1Hour = PhoenixUtil.checkJsonNodeAndReturnValue(rates[2], "integer")
        rate1HalfHour = PhoenixUtil.checkJsonNodeAndReturnValue(rates[8], "integer")
        rate2Hour = PhoenixUtil.checkJsonNodeAndReturnValue(rates[3], "integer")
        # TODO: Investigate this: rate2HalfHour = PhoenixUtil.checkJsonNodeAndReturnValue(rates[""], "integer")
        rate3Hour = PhoenixUtil.checkJsonNodeAndReturnValue(rates[4], "integer")
        # TODO: Investigate this:  rate3HalfHour = PhoenixUtil.checkJsonNodeAndReturnValue(rates[""], "integer")
        rate4Hour = PhoenixUtil.checkJsonNodeAndReturnValue(rates[5], "integer")
        rateOvernight = PhoenixUtil.checkJsonNodeAndReturnValue(rates[6], "integer")
        client.rate15Min = rate15Min
        client.rate30Min = rate30Min
        client.rate45Min = rate45Min
        client.rate1Hour = rate1Hour
        client.rate1HalfHour = rate1HalfHour
        client.rate2Hour = rate2Hour
        client.rate2HalfHour = 0
        client.rate3Hour = rate3Hour
        client.rate3HalfHour = 0
        client.rate4Hour = rate4Hour
        client.rateOvernight = rateOvernight
        return client

    def read_profile(self, user_id):
        json_data = self.connect_and_retrieve(f"/api/ProfileView/{user_id}")
        data = {}
        result = json_data["Result"]
        data["available"] = result[PhoenixUtil.e_node()[::-1]]["availableToday"]
        data["userId"] = result["userId"]
        data["nickname"] = result["nickname"]
        data["registeredDate"] = result["registeredDate"]
        data["ethnicity"] = result["interview"]["ethnicity"]
        data["dressSize"] = result["interview"]["dressSize"]
        data["height"] = result["interview"]["height"]
        data["eyeColour"] = result["interview"]["eyeColour"]
        data["hairColour"] = result["interview"]["hairColour"]
        data["hairLength"] = result["interview"]["hairLength"]
        data["chestSize"] = result["interview"]["chestSize"]
        data["age"] = result["is"]["age"]
        data["nationality"] = result["is"]["nationality"]
        data["verified"] = result["is"]["verified"]
        data["ratings"] = result["ratings"]["total"]
        data["positive"] = result["ratings"]["positive"]
        data["negative"] = result["ratings"]["negative"]
        data["neutral"] = result["ratings"]["neutral"]
        data["disputes"] = result["ratings"]["disputes"]
        data["town"] = result["location"]["town"]
        data["county"] = result["location"]["county"]
        data["country"] = result["location"]["country"]
        data["region"] = result["location"]["region"]
        data["postCode"] = result["location"]["postCode"]
        data["station"] = result["location"]["station"]
        data["summary"] = result["descriptions"]["summary"]
        if result["preferences"]["enjoys"] is not None:
            sorted_string = json.dumps(sorted(result["preferences"]["enjoys"]))
            data["preferences"] = sorted_string
        else:
            data["preferences"] = None
        return data

    def read_rates(self, user_id):
        json_data = self.connect_and_retrieve(f"/api/{PhoenixUtil.e2_node()[::-1]}/Rates?userId={user_id}")
        in_rates = json_data["Result"]["inRates"]
        rates_dictionary = {}
        if len(in_rates) > 0:
            for rate in in_rates:
                rates_dictionary[rate["rateId"]] = rate["value"]
        return rates_dictionary

    def read_email(self, user_id):
        json_data = self.connect_and_retrieve(f"/api/content/profile/socials-contact-info/{user_id}")
        if json_data is not None:
            return json_data["Result"]["email"]
        return None
    def read_telephone_number(self, user_id):
        json_data = self.connect_and_retrieve(f"/api/Content/Profile/phonenumber/{user_id}/MobileNumber?v=2.0")
        if json_data is not None:
            telephone_raw = json_data["Result"]
            telephone = f"+{str(telephone_raw)[:-2]}"
            return telephone
        # if it is None, then perhaps we need to call another endpoint for it.
        json_data = self.connect_and_retrieve(f"/api/Content/Profile/phonenumber/{user_id}/PhoneNumber")
        if json_data is not None:
            telephone_raw = json_data["Result"]
            telephone = f"+44{str(telephone_raw)[:-2]}"
            return telephone
        return "-"
