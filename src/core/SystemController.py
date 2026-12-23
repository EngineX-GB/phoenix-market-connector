import threading

from util.PhoenixIOUtil import PhoenixIOUtil


class SystemController:

    def __init__(self, connector, connector_v2, feedback_loader, feedbackv2_loader, servicereportv2_loader):
        self.connector = connector
        self.connector_v2 = connector_v2
        self.feedback_loader = feedback_loader
        self.feedbackv2_loader = feedbackv2_loader
        self.servicereportv2_loader = servicereportv2_loader


    # if the system is fetching a selection of user ids, then there is no need to
    # block the process from running again, since latest records will only be stored in
    # the database if they don't exist already.
    # isGlobal will determine if it will fetch all the feedback results or just page 1 of the results
    # isGlobal=True (All the feedback results since the user was active)
    # isGlobal=False (Only page 1 of the feedback results)
    def run_feedbackv2_load(self, userIds : list[str], isGlobal : bool):
        if len(userIds) == 0:
            return PhoenixIOUtil.handle_response_message(
                "ERROR", "A job was submitted to download feedback-v2 entries for 0 userIds.", "")
        load_thread = threading.Thread(target=self.feedbackv2_loader.load_by_userId, args=(userIds, isGlobal), name="load-feedback-v2-by-userids")
        load_thread.start()
        return PhoenixIOUtil.handle_response_message("STARTED", "A load for feedback-v2 has started.", "")

    def run_servicereportv2_load(self, userIds : list[str], isGlobal: bool):
        if len(userIds) == 0:
            return PhoenixIOUtil.handle_response_message(
                "ERROR", "A job was submitted to download feedback-v2 entries for 0 userIds.", "")
        load_thread = threading.Thread(target=self.servicereportv2_loader.load_by_userId, args=(userIds, isGlobal),
                                       name="load-servicereport-v2-by-userids")
        load_thread.start()
        return PhoenixIOUtil.handle_response_message("STARTED", "A load for servicereport-v2 has started.", "")

    def run_load(self, load_type, parameter):
        # if the load_type = region, then parameter could be 1,2 3,n
        if load_type == "region":
            thread_name = "LOAD_REGION_" + parameter  # e.g. LOAD_REGION_1
            # check that there is no existing thread running this process:
            if self.is_thread_running(thread_name):
                return PhoenixIOUtil.handle_response_message("ERROR",
                                                             f"A load for region {parameter} is currently in progress.","")
            # initialise required I/O for this workflow
            self.connector.start()
            load_thread = threading.Thread(target=self.connector.main, args=(parameter,), name=thread_name)
            load_thread.start()
            return PhoenixIOUtil.handle_response_message("STARTED", f"A load for region {parameter} has started.","")

        elif load_type == "all-regions":
            thread_name = "LOAD_ALL_REGIONS"  # e.g. LOAD_REGION_1
            # check that there is no existing thread running this process:
            if self.is_thread_running(thread_name):
                return PhoenixIOUtil.handle_response_message("ERROR",
                                                             f"A load for all regions is currently in progress.","")
            # initialise required I/O for this workflow
            self.connector.start()

            load_thread = threading.Thread(target=self.connector.runLoadForAllRegions, args=(), name=thread_name)
            load_thread.start()
            return PhoenixIOUtil.handle_response_message("STARTED", f"A load for all regions has started.","")

        elif load_type == "feedback":
            # refers to the v1 (legacy) feedback loader. To remove at a later date
            thread_name = "LOAD_FEEDBACK"
            if self.is_thread_running(thread_name):
                return PhoenixIOUtil.handle_response_message("ERROR","Feedback loading is currently in progress.","")
            load_thread = threading.Thread(target=self.feedback_loader.main, args=(["feedback","--standard"],), name=thread_name)
            load_thread.start()
            return PhoenixIOUtil.handle_response_message("STARTED", "Feedback loading has started.", "")

        elif load_type == "feedback-v2":
            # refers to the v2 (modern) feedback loader.
            thread_name = "LOAD_FEEDBACK_V2"
            if self.is_thread_running(thread_name):
                return PhoenixIOUtil.handle_response_message("ERROR", "Feedback-v2 loading is currently in progress.", "")
            load_thread = threading.Thread(target=self.feedbackv2_loader.execute, args=(["feedback-v2", "--standard"],),
                                           name=thread_name)
            load_thread.start()
            return PhoenixIOUtil.handle_response_message("STARTED", "Feedback-v2 loading has started.", "")

        elif load_type == "servicereports":
            thread_name = "LOAD_SERVICEREPORTS"
            if self.is_thread_running(thread_name):
                return PhoenixIOUtil.handle_response_message("ERROR", "Service report loading is currently in progress.", "")
            load_thread = threading.Thread(target=self.servicereportv2_loader.execute, args=(["servicereports", "--standard"],),
                                           name=thread_name)
            load_thread.start()
            return PhoenixIOUtil.handle_response_message("STARTED", "Service report loading has started.", "")

        # **** 2026-12-23: V2 API calls (in experimentation) **********************************************************

        if load_type == "region-v2":
            thread_name = "LOAD_REGION_V2_" + parameter  # e.g. LOAD_REGION_1
            # check that there is no existing thread running this process:
            if self.is_thread_running(thread_name):
                return PhoenixIOUtil.handle_response_message("ERROR",
                                                             f"(v2) A load for region {parameter} is currently in progress.","")
            # initialise required I/O for this workflow
            self.connector_v2.start()
            load_thread = threading.Thread(target=self.connector_v2.load, args=(parameter,), name=thread_name)
            load_thread.start()
            return PhoenixIOUtil.handle_response_message("STARTED", f"(v2) A load for region {parameter} has started.","")

        elif load_type == "all-regions-v2":
            thread_name = "LOAD_ALL_REGIONS_V2"  # e.g. LOAD_REGION_1
            # check that there is no existing thread running this process:
            if self.is_thread_running(thread_name):
                return PhoenixIOUtil.handle_response_message("ERROR",
                                                             f"(v2) A load for all regions is currently in progress.","")
            # initialise required I/O for this workflow
            self.connector_v2.start()
            load_thread = threading.Thread(target=self.connector_v2.runLoadForAllRegions, args=(), name=thread_name)
            load_thread.start()
            return PhoenixIOUtil.handle_response_message("STARTED", f"(v2) A load for all regions has started.","")

    def is_thread_running(self, thread_name):
        thread_list = threading.enumerate()
        for t in thread_list:
            if t.name == thread_name:
                return True
        return False
