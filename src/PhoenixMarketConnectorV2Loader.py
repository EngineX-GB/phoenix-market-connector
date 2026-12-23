import sys
import time

import requests

from PhoenixClientDataV2Loader import PhoenixClientDataV2Loader
from PhoenixClientListV2Loader import PhoenixClientListV2Loader
from service.ClientService import ClientService
from util.PhoenixUtil import PhoenixUtil


# 2026-12-22: This is the new market connector for the v2 API.
# This will soon make the v1 API obsolete.
# This is only available for the service - not for the portable runner until it's proven end to end that it works.
class PhoenixMarketConnectorV2Loader:

    # functions
    # runLoadForAllRegions -
    # main (params: regionId) - takes the regionId and gets the list of userIds available in the region
    # processDiscoveredUserIdList - compares the list of user_ids with the list containing the userIds already captured.

    def __init__(self, property_manager, persistence, isServiceMode):
        self.property_manager = property_manager
        self.persistence = persistence
        self.phoenix_client_data_v2_loader = PhoenixClientDataV2Loader(property_manager, persistence, isServiceMode)
        self.isServiceMode = isServiceMode


    def start(self):
        self.persistence.start()

    def load(self, region):
        regionString = PhoenixUtil.resolveRegionCode(region)
        if regionString is not None:
            clientListLoader = PhoenixClientListV2Loader(self.property_manager)
            user_id_set = clientListLoader.load(regionString)
            self.processDiscoveredUserIdList(user_id_set)
            if self.isServiceMode:
                ClientService.send_notification(self.property_manager.getClientServiceEndpoint(), "update",
                                                "load-region",
                                                "OK", f"Loading Region {region} is complete.")
        else:
            print(f"[ERROR] Region ID {region} is not valid. It must be either [1-12, 14]")
            if self.isServiceMode:
                ClientService.send_notification(self.property_manager.getClientServiceEndpoint(), "update",
                                                "load-region",
                                                "ERROR",
                                                f"Loading region {region} failed. Region ID {region} is not valid.")
        print("[INFO] Completed")

    def extractUserId(self, userProfileList):
        userIdList = []
        for url in userProfileList:
            userIdList.append(PhoenixUtil.extractUserId(url))
        return userIdList

    def processDiscoveredUserIdList(self, user_id_set):
        userProfileList = self.extractUserProfile(
            user_id_set)  # takes the user_ids and returns the list of profile urls
        # here filter the list to only process user profiles that have NOT been processed already (for today)
        userProfileList = self.persistence.getOutstandingUserProfiles(userProfileList)

        # have to do a tedious approach to go through the user profile urls and get the user ids to pass it into the new
        # function to retrieve the data - these are the user ids that are outstanding that need to be downloaded

        # Note: userProfileList and userIdList are the same - userProfileList is an array with the user's urls, where as
        # userIdList contains the user's userIds.
        userIdList = self.extractUserId(userProfileList)

        # here invoke a method to loop through the profiles
        records = self.getProfileDetails(userIdList)
        # generate the feed file
        if len(records) > 0:
            self.persistence.save(records)
        # update the list of users that you've already downloaded data for
        self.persistence.updateUserTempDataFile(userProfileList)

    def extractUserProfile(self, user_id_set: set) -> list[str]:
        user_profile_pages = []
        for userid in user_id_set:
            user_profile_pages.append(self.property_manager.getProviderUrl() + "/viewProfile.asp?userID=" + userid)
        return user_profile_pages

    def getProfileDetails(self, userIdList):
        clientRecords = []
        try:
            for userId in userIdList:
                rec = self.phoenix_client_data_v2_loader.read_profile_data(userId)
                if rec is None:
                    print("[WARN] Identified NULL Client reference for [" + rec.urlPage + "]")
                else:
                    clientRecords.append(rec)
                time.sleep(2) # put a sleep of one second following each request.
            return clientRecords
        except (KeyboardInterrupt, requests.exceptions.HTTPError, requests.exceptions.ConnectionError, Exception) as e:
            print("[WARN] Ending script due to interrupt signal....Records captured : " + str(len(clientRecords)))
            print(f"[WARN] Exception Message : {e}")
            self.persistence.save(clientRecords)
            # update the filter userid list
            urls = []
            for c in clientRecords:
                # get URLS for the filter list file
                urls.append(c.urlPage)
            self.persistence.updateUserTempDataFile(urls)
            sys.exit(0)

    def runLoadForAllRegions(self):
        self.load("1")
        self.load("2")
        self.load("3")
        self.load("4")
        self.load("5")
        self.load("6")
        self.load("7")
        self.load("8")
        self.load("9")
        self.load("10")
        self.load("11")
        self.load("12")
        self.load("14")
