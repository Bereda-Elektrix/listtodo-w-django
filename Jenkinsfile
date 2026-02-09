pipeline {
    agent {
        docker {
            image 'python:3.11-slim'
            args '-u --user 0:0'
        }
    }
    
    environment {
        PYTHONDONTWRITEBYTECODE = '1'
        PYTHONUNBUFFERED = '1'
        DEBUG = 'True'
    }
    
    stages {
        stage('System Dependencies') {
            steps {
                sh '''
                    apt-get update
                    apt-get install -y curl gnupg2 unixodbc-dev gcc g++
                    
                    # Add Microsoft repo for ODBC Driver 18
                    curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg
                    curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list | tee /etc/apt/sources.list.d/mssql-release.list
                    sed -i 's|deb \\[|deb [signed-by=/usr/share/keyrings/microsoft-prod.gpg |' /etc/apt/sources.list.d/mssql-release.list
                    
                    apt-get update
                    ACCEPT_EULA=Y apt-get install -y msodbcsql18
                '''
            }
        }
        
        stage('Install Requirements') {
            steps {
                sh 'pip install --upgrade pip'
                sh 'pip install -r requirements.txt'
            }
        }
        
        stage('Run Tests') {
            steps {
                sh 'python manage.py test'
            }
        }
    }
    
    post {
        always {
            // Wyczyść workspace po zakończeniu (ale upewnij się, że jesteśmy w kontekście noda)
            script {
                try {
                    deleteDir()
                } catch (Exception e) {
                    echo "Could not clean workspace: ${e}"
                }
            }
        }
    }
}
