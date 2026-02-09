pipeline {
    agent {
        docker {
            image 'python:3.11-slim'
            args '-u 0:0'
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

        stage('Linting') {
            steps {
                echo 'Running Flake8 Linting...'
                // Stop the build if there are Python syntax errors or undefined names
                sh 'flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics'
                // exit-zero treats all errors as warnings. The GitHub editor is 127 chars wide
                sh 'flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics'
            }
        }

        stage('Security Audit') {
            steps {
                echo 'Running Bandit Security Scan...'
                // Recursive scan, skipping tests folders, .venv, and skipping B101 (assert used)
                sh 'bandit -r . --exclude .venv,tests,scripts,docker --skip B101 -f screen || true'
            }
        }
        
        stage('Run Tests & Coverage') {
            steps {
                sh 'coverage run manage.py test'
                sh 'coverage report'
                sh 'coverage html'
            }
        }
    }
    
    post {
        always {
            // Archive artifacts
            archiveArtifacts artifacts: 'htmlcov/**/*', allowEmptyArchive: true
            echo "Pipeline finished"
        }
    }
}
