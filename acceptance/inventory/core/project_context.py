class ProjectContext:


    stack = {

        "backend": {
            "framework":"Django",
            "api":"Django REST Framework",
            "python":"3.11"
        },


        "frontend":{
            "framework":"React",
            "builder":"Vite",
            "version":"18"
        }

    }



    def get(self):

        return self.stack